"""Mixed Chinese/Latin dictation, ambiguous targets and ordinary session guards."""

import asyncio

import pytest
from brain_host import as_brain_host
from test_instant import NoNetwork, ack, client, send, until

from freefall import instant
from freefall.audio.utterance import is_stop


@pytest.mark.parametrize(
    "text,line",
    [
        ("打开chatgpt", 'open "ChatGPT"'),
        ("请帮我打开 Chat GPT。", 'open "ChatGPT"'),
        ("打开 Chrome！", 'open "Google Chrome"'),
        ("启动备忘录", 'open "Notes"'),
        ("打开下载文件夹", 'open "Downloads"'),
        ("往下滚", "scroll 50 50 0 360"),
        ("向上滑一点", "scroll 50 50 0 -120"),
        ("向下翻两页", "scroll 50 50 0 170"),
        ("下一页", "scroll 50 50 0 120"),
        ("下一个标签页", "press control+tab"),
        ("切换到上一个标签页", "press control+shift+tab"),
        ("刷新页面", "press cmd+r"),
        ("新建标签页", "press cmd+t"),
        ("双击这里", "double 50 50"),
    ],
)
def test_exact_requests(text, line):
    intent = instant.match(text, platform="macos", app="Safari")
    assert instant.plan(intent, 100, 100, (50, 50)) == [line]


@pytest.mark.parametrize(
    "text",
    [
        "不要打开微信",
        "打开微信然后发消息",
        "打开 ChatGPT 并提问",
        "打开设置里的声音",
        "打开chatgpt and search",
        "打开这个",
        "打开/Applications",
        "打开新标签页",
        "帮我刷新页面",
        "点击发送",
        "向下翻11页",
        "取消订阅",
        "关掉所有窗口",
    ],
)
def test_never_guess_a_partial_request_or_browser(text):
    assert instant.match(text, platform="macos", app="Xcode") is None


def test_stop_is_a_whole_utterance():
    assert is_stop("停一下！") and is_stop("停止当前任务。")
    assert not is_stop("停止播放音乐") and not is_stop("取消订单")


def test_mac_shortcuts_need_no_planner(monkeypatch):
    as_brain_host(monkeypatch, "macos")
    network = NoNetwork(monkeypatch)

    async def run():
        async with client("background") as (ws, session):
            session.platform = "macos"
            for text, expected in [("打开chatgpt", 'open "ChatGPT"'), ("关闭浏览器", 'say "请指明')]:
                await send(ws, "input.text.append", text=text)
                command = (await until(ws, "computer.commands"))["cmds"][0]
                assert command["line"].startswith(expected)
                await ack(ws, command)
                await asyncio.wait_for(session.job, 1)
            session.modes.add("guide")
            session.mode = "guide"
            await send(ws, "input.text.append", text="打开 ChatGPT")
            command = (await until(ws, "computer.commands"))["cmds"][0]
            assert command["line"].startswith('say "') and "ChatGPT" in command["line"]
            await ack(ws, command)
            await asyncio.wait_for(session.job, 1)

    asyncio.run(run())
    assert not network.calls


@pytest.mark.parametrize(
    "text", ["向下滚动", "双击这里", "切换到上一个标签页", "启动 ChatGPT", "打开 chatgpt", "把freefall移动到屏幕中间来"]
)
def test_chinese_guide_only_explains(text):
    intent = instant.match(text, platform="macos", app="Safari")
    guided = instant.mac_guidance(text, intent, guide=True)
    assert guided.kind == "say"
    assert instant.plan(guided, 800, 600)[0].startswith('say "')


@pytest.mark.parametrize("speed,expected", [(None, 1.5), ("fast", 0.75), ("careful", 2.25)])
def test_session_speed_only_changes_the_screen_response_wait(monkeypatch, speed, expected):
    from freefall.config import Config
    from freefall.server.session import NoModel, Session

    as_brain_host(monkeypatch, "macos")
    cfg = Config(provider="fake:demo", decider="fake", app_response_timeout_s=1.5)
    session = Session(cfg)
    data = dict(modes=["dry-run"], mode="dry-run", platform="macos")
    if speed is not None:
        data["response_speed"] = speed
    asyncio.run(session.create(data))
    assert session.brain(model=NoModel()).cfg.app_response_timeout_s == expected
    assert cfg.app_response_timeout_s == 1.5
    assert session.confirmations
    with pytest.raises(ValueError, match="response_speed"):
        asyncio.run(session.create(dict(data, response_speed="unsafe")))
