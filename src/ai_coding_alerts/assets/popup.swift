import Cocoa

final class PopupWindow: NSWindow {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { true }
}

final class PopupContentView: NSVisualEffectView {
    var onClick: (() -> Void)?

    override func mouseDown(with event: NSEvent) {
        onClick?()
    }
}

final class PopupController: NSObject {
    private var windows: [NSWindow] = []
    private var closed = false

    func show(kind: String, title: String, message: String, subtitle: String, duration: TimeInterval, allScreens: Bool) {
        let screens = allScreens ? NSScreen.screens : [Self.currentScreen()]
        for screen in screens {
            let window = makeWindow(kind: kind, title: title, message: message, subtitle: subtitle, screen: screen)
            windows.append(window)
            window.orderFrontRegardless()
        }
        if let first = windows.first {
            first.makeKeyAndOrderFront(nil)
        }
        if duration > 0 {
            Timer.scheduledTimer(withTimeInterval: duration, repeats: false) { [weak self] _ in
                self?.closePopup()
            }
        }
    }

    @objc func closePopup() {
        guard !closed else { return }
        closed = true
        for window in windows {
            window.orderOut(nil)
            window.close()
        }
        NSApplication.shared.terminate(nil)
    }

    private func makeWindow(kind: String, title: String, message: String, subtitle: String, screen: NSScreen) -> NSWindow {
        let width: CGFloat = 640
        let height: CGFloat = 230
        let origin = NSPoint(x: screen.frame.midX - width / 2, y: screen.frame.midY - height / 2)
        let window = PopupWindow(
            contentRect: NSRect(origin: origin, size: NSSize(width: width, height: height)),
            styleMask: [.borderless],
            backing: .buffered,
            defer: false
        )
        window.level = .screenSaver
        window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .ignoresCycle]
        window.isOpaque = false
        window.backgroundColor = .clear
        window.hasShadow = true
        window.isReleasedWhenClosed = false
        window.animationBehavior = .alertPanel

        let content = PopupContentView(frame: NSRect(x: 0, y: 0, width: width, height: height))
        content.material = .hudWindow
        content.blendingMode = .behindWindow
        content.state = .active
        content.wantsLayer = true
        content.layer?.cornerRadius = 22
        content.layer?.masksToBounds = true
        content.onClick = { [weak self] in self?.closePopup() }
        window.contentView = content

        let accent = NSView(frame: NSRect(x: 0, y: 0, width: 8, height: height))
        accent.wantsLayer = true
        accent.layer?.backgroundColor = Self.accentColor(for: kind).cgColor
        content.addSubview(accent)

        let titleLabel = NSTextField(labelWithString: title)
        titleLabel.frame = NSRect(x: 28, y: 166, width: 584, height: 34)
        titleLabel.font = NSFont.systemFont(ofSize: 25, weight: .bold)
        titleLabel.textColor = .labelColor
        titleLabel.lineBreakMode = .byTruncatingTail
        content.addSubview(titleLabel)

        if !subtitle.isEmpty {
            let subtitleLabel = NSTextField(labelWithString: subtitle)
            subtitleLabel.frame = NSRect(x: 28, y: 145, width: 584, height: 18)
            subtitleLabel.font = NSFont.systemFont(ofSize: 12, weight: .medium)
            subtitleLabel.textColor = .secondaryLabelColor
            subtitleLabel.lineBreakMode = .byTruncatingTail
            content.addSubview(subtitleLabel)
        }

        let messageLabel = NSTextField(labelWithString: message)
        messageLabel.frame = NSRect(x: 28, y: 72, width: 584, height: 66)
        messageLabel.font = NSFont.systemFont(ofSize: 16, weight: .regular)
        messageLabel.textColor = .labelColor
        messageLabel.lineBreakMode = .byWordWrapping
        messageLabel.maximumNumberOfLines = 3
        messageLabel.preferredMaxLayoutWidth = 584
        content.addSubview(messageLabel)

        let hintLabel = NSTextField(labelWithString: dismissHint)
        hintLabel.frame = NSRect(x: 28, y: 28, width: 300, height: 18)
        hintLabel.font = NSFont.systemFont(ofSize: 11, weight: .regular)
        hintLabel.textColor = .tertiaryLabelColor
        content.addSubview(hintLabel)

        let button = NSButton(frame: NSRect(x: 508, y: 22, width: 104, height: 34))
        button.title = buttonTitle
        button.bezelStyle = .rounded
        button.controlSize = .large
        button.target = self
        button.action = #selector(closePopup)
        button.keyEquivalent = "\r"
        content.addSubview(button)

        return window
    }

    private static func accentColor(for kind: String) -> NSColor {
        switch kind {
        case "attention":
            return .systemOrange
        case "complete":
            return .systemGreen
        default:
            return .systemBlue
        }
    }

    private static func currentScreen() -> NSScreen {
        let mouseLocation = NSEvent.mouseLocation
        if let screen = NSScreen.screens.first(where: { NSMouseInRect(mouseLocation, $0.frame, false) }) {
            return screen
        }
        return NSScreen.main ?? NSScreen.screens[0]
    }
}

func argumentValue(named name: String, default fallback: String) -> String {
    let arguments = CommandLine.arguments
    guard let index = arguments.firstIndex(of: name), index + 1 < arguments.count else {
        return fallback
    }
    return arguments[index + 1]
}

let kind = argumentValue(named: "--kind", default: "info")
let title = argumentValue(named: "--title", default: "AI Coding Alerts")
let message = argumentValue(named: "--message", default: "Notification")
let subtitle = argumentValue(named: "--subtitle", default: "")
let durationText = argumentValue(named: "--duration", default: "8")
let duration = TimeInterval(durationText) ?? 8
let allScreens = CommandLine.arguments.contains("--all-screens")
let dismissHint = argumentValue(named: "--hint", default: "Click or press Esc to dismiss")
let buttonTitle = argumentValue(named: "--button", default: "OK")

let application = NSApplication.shared
application.setActivationPolicy(.accessory)
application.activate(ignoringOtherApps: true)

let controller = PopupController()
controller.show(kind: kind, title: title, message: message, subtitle: subtitle, duration: duration, allScreens: allScreens)

NSEvent.addLocalMonitorForEvents(matching: .keyDown) { event in
    if event.keyCode == 53 {
        controller.closePopup()
        return nil
    }
    return event
}

application.run()
