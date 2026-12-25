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

func argumentValue(named name: String, default fallback: String) -> String {
    let arguments = CommandLine.arguments
    guard let index = arguments.firstIndex(of: name), index + 1 < arguments.count else {
        return fallback
    }
    return arguments[index + 1]
}

func hexColor(_ hex: String) -> NSColor? {
    var value = hex.trimmingCharacters(in: .whitespacesAndNewlines)
    if value.hasPrefix("#") { value.removeFirst() }
    guard value.count == 6, let rgb = UInt64(value, radix: 16) else { return nil }
    let red = CGFloat((rgb >> 16) & 0xff) / 255.0
    let green = CGFloat((rgb >> 8) & 0xff) / 255.0
    let blue = CGFloat(rgb & 0xff) / 255.0
    return NSColor(calibratedRed: red, green: green, blue: blue, alpha: 1.0)
}

final class PopupController: NSObject {
    private var windows: [NSWindow] = []
    private var closed = false

    func show(options: PopupOptions) {
        let screens = options.allScreens ? NSScreen.screens : [Self.currentScreen()]
        for screen in screens {
            let window = makeWindow(options: options, screen: screen)
            windows.append(window)
            window.orderFrontRegardless()
        }
        if let first = windows.first {
            first.makeKeyAndOrderFront(nil)
        }
        if options.duration > 0 {
            Timer.scheduledTimer(withTimeInterval: options.duration, repeats: false) { [weak self] _ in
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

    private func makeWindow(options: PopupOptions, screen: NSScreen) -> NSWindow {
        let width = CGFloat(options.width)
        let height = CGFloat(options.height)
        let frame = screen.visibleFrame
        let margin: CGFloat = 60
        let y: CGFloat
        switch options.position {
        case "top":
            y = frame.maxY - height - margin
        case "bottom":
            y = frame.minY + margin
        default:
            y = frame.midY - height / 2
        }
        let origin = NSPoint(x: frame.midX - width / 2, y: y)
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

        let padding: CGFloat = 28
        let textWidth = width - padding * 2

        let accent = NSView(frame: NSRect(x: 0, y: 0, width: 8, height: height))
        accent.wantsLayer = true
        accent.layer?.backgroundColor = options.accent.cgColor
        content.addSubview(accent)

        let titleHeight: CGFloat = 34
        let titleY = height - padding - titleHeight + 6
        let titleLabel = NSTextField(labelWithString: options.title)
        titleLabel.frame = NSRect(x: padding, y: titleY, width: textWidth, height: titleHeight)
        titleLabel.font = NSFont.systemFont(ofSize: 25, weight: .bold)
        titleLabel.textColor = .labelColor
        titleLabel.lineBreakMode = .byTruncatingTail
        content.addSubview(titleLabel)

        var cursorY = titleY
        if !options.subtitle.isEmpty {
            let subtitleLabel = NSTextField(labelWithString: options.subtitle)
            let subtitleY = titleY - 21
            subtitleLabel.frame = NSRect(x: padding, y: subtitleY, width: textWidth, height: 18)
            subtitleLabel.font = NSFont.systemFont(ofSize: 12, weight: .medium)
            subtitleLabel.textColor = .secondaryLabelColor
            subtitleLabel.lineBreakMode = .byTruncatingTail
            content.addSubview(subtitleLabel)
            cursorY = subtitleY
        }

        let bottomReserve: CGFloat = 62
        let messageTop = cursorY - 8
        let messageHeight = max(24, messageTop - bottomReserve)
        let messageLabel = NSTextField(labelWithString: options.message)
        messageLabel.frame = NSRect(x: padding, y: bottomReserve, width: textWidth, height: messageHeight)
        messageLabel.font = NSFont.systemFont(ofSize: 16, weight: .regular)
        messageLabel.textColor = .labelColor
        messageLabel.lineBreakMode = .byWordWrapping
        messageLabel.maximumNumberOfLines = max(1, Int(messageHeight / 22))
        messageLabel.preferredMaxLayoutWidth = textWidth
        content.addSubview(messageLabel)

        let hintLabel = NSTextField(labelWithString: options.hint)
        hintLabel.frame = NSRect(x: padding, y: 24, width: textWidth - 130, height: 18)
        hintLabel.font = NSFont.systemFont(ofSize: 11, weight: .regular)
        hintLabel.textColor = .tertiaryLabelColor
        content.addSubview(hintLabel)

        let button = NSButton(frame: NSRect(x: width - padding - 104, y: 18, width: 104, height: 34))
        button.title = options.button
        button.bezelStyle = .rounded
        button.controlSize = .large
        button.target = self
        button.action = #selector(closePopup)
        button.keyEquivalent = "\r"
        content.addSubview(button)

        return window
    }

    private static func currentScreen() -> NSScreen {
        let mouseLocation = NSEvent.mouseLocation
        if let screen = NSScreen.screens.first(where: { NSMouseInRect(mouseLocation, $0.frame, false) }) {
            return screen
        }
        return NSScreen.main ?? NSScreen.screens[0]
    }
}

struct PopupOptions {
    var kind: String
    var title: String
    var message: String
    var subtitle: String
    var duration: TimeInterval
    var allScreens: Bool
    var hint: String
    var button: String
    var accent: NSColor
    var width: Double
    var height: Double
    var position: String

    static func fromArguments() -> PopupOptions {
        let kind = argumentValue(named: "--kind", default: "info")
        let defaultAccent: NSColor
        switch kind {
        case "attention": defaultAccent = .systemOrange
        case "complete": defaultAccent = .systemGreen
        default: defaultAccent = .systemBlue
        }
        let accent = hexColor(argumentValue(named: "--accent", default: "")) ?? defaultAccent
        return PopupOptions(
            kind: kind,
            title: argumentValue(named: "--title", default: "AI Coding Alerts"),
            message: argumentValue(named: "--message", default: "Notification"),
            subtitle: argumentValue(named: "--subtitle", default: ""),
            duration: TimeInterval(argumentValue(named: "--duration", default: "8")) ?? 8,
            allScreens: CommandLine.arguments.contains("--all-screens"),
            hint: argumentValue(named: "--hint", default: "Click or press Esc to dismiss"),
            button: argumentValue(named: "--button", default: "OK"),
            accent: accent,
            width: Double(argumentValue(named: "--width", default: "640")) ?? 640,
            height: Double(argumentValue(named: "--height", default: "230")) ?? 230,
            position: argumentValue(named: "--position", default: "center")
        )
    }
}

let application = NSApplication.shared
application.setActivationPolicy(.accessory)
application.activate(ignoringOtherApps: true)

let controller = PopupController()
controller.show(options: PopupOptions.fromArguments())

NSEvent.addLocalMonitorForEvents(matching: .keyDown) { event in
    if event.keyCode == 53 {
        controller.closePopup()
        return nil
    }
    return event
}

application.run()
