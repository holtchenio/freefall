import AppKit
import FreefallCore
import SwiftUI
import Testing
@testable import FreefallApp

@MainActor
struct CommandWindowTests {
    @Test func longContentsStayWithinScreenAndKeepTheirSize() {
        _ = NSApplication.shared
        let state = onboardingState()
        state.shortcutNote = SystemShortcuts.note(.defaultTalk)
        state.showAnswer(String(repeating: "检查一下这个窗口。\n", count: 80))
        let host = PopoverView(state: state).host(visibleHeight: 450)
        #expect(host.view.frame.size == CGSize(width: 360, height: 386))
        state.answer = nil
        host.view.layoutSubtreeIfNeeded()
        #expect(host.view.frame.height == 386)
        let compact = PopoverView(state: state).host(visibleHeight: 950)
        #expect(compact.view.frame.height < 640)
        #expect(compact.view.frame.height > 240)
    }

    @Test func centerRequestIsLocalAndExact() {
        let state = onboardingState()
        var centered = 0
        state.centerCommandWindow = { centered += 1 }
        state.ask("把freefall移动到屏幕中间来")
        state.ask("请帮我把 Freefall 窗口居中。")
        #expect(centered == 2)
        #expect(state.pendingText.isEmpty)
        #expect(!AppState.centersCommandWindow("别把 Freefall 移到中间"))
        #expect(!AppState.centersCommandWindow("Freefall 居中，然后关闭窗口"))
    }

    @Test func speedPreservesTheDefaultAndExplicitSpeechChoices() {
        let state = onboardingState()
        state.speed = 0.5
        #expect(state.responseSpeed == nil)
        state.speed = 1
        #expect(state.responseSpeed == .fast)
        state.speed = 0
        #expect(state.responseSpeed == .careful)
        state.voiceLanguage = ""
        #expect(AppState(store: state.defaults).voiceLanguage == "")
        state.voiceLanguage = "zh"
        #expect(state.brainArguments.suffix(2) == ["--stt-language", "zh"])
    }
}
