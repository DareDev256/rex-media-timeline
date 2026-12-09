// The grey orb in Rex's bottom bar, and the Fresh tray: new renders float beside it for a few seconds, then leave.
import Cocoa
import CoreServices
import QuickLookThumbnailing

let rexBundle = "com.superlogical.rex"

/// The settings the Mac side needs. The panel inside the window reads and writes these.
enum Pref {
    static let store = UserDefaults.standard
    static var orb: String { store.string(forKey: "orb") ?? "always" }          // always | hover | off
    static var renders: String { store.string(forKey: "renders") ?? "hover" }    // hover | popup | off
    static var stay: Int { store.object(forKey: "stay") as? Int ?? 7 }
    static var greet: Bool { store.object(forKey: "greet") as? Bool ?? true }
    static func set(_ key: String, _ value: String) {
        switch (key, value) {
        case ("orb", "always"), ("orb", "hover"), ("orb", "off"), ("renders", "hover"), ("renders", "popup"), ("renders", "off"): store.set(value, forKey: key)
        case ("stay", "4"), ("stay", "7"), ("stay", "15"): store.set(Int(value)!, forKey: key)
        case ("greet", "on"), ("greet", "off"): store.set(value == "on", forKey: key)
        default: break
        }
    }
    static var json: String { "{\"orb\":\"\(orb)\",\"renders\":\"\(renders)\",\"stay\":\"\(stay)\",\"greet\":\"\(greet ? "on" : "off")\"}" }
}

/// Rex's front window, in Cocoa coordinates. Window bounds need no screen recording permission.
func rexWindow() -> NSRect? {
    guard let pid = NSRunningApplication.runningApplications(withBundleIdentifier: rexBundle).first?.processIdentifier,
          let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] else { return nil }
    for w in list where (w[kCGWindowOwnerPID as String] as? pid_t) == pid && (w[kCGWindowLayer as String] as? Int) == 0 {
        guard let b = w[kCGWindowBounds as String] as? NSDictionary, let r = CGRect(dictionaryRepresentation: b), r.width > 500, r.height > 300 else { continue }
        return NSRect(x: r.minX, y: NSScreen.screens[0].frame.height - r.maxY, width: r.width, height: r.height)
    }
    return nil
}
/// Where the orb sits: in the empty middle of Rex's sidebar footer.
/// The orb lives in the sidebar footer. With the sidebar hidden (or on the right) it floats at the top edge of the window, centred.
func sidebarShown() -> Bool {
    guard let d = UserDefaults(suiteName: rexBundle) else { return true }
    return !d.bool(forKey: "Workspace.sidebarCollapsed") && (d.string(forKey: "Workspace.sidebarPosition") ?? "left") == "left"
}
func orbSpot() -> NSPoint? {
    guard let w = rexWindow() else { return nil }
    return sidebarShown() ? NSPoint(x: w.minX + 105, y: w.minY + 25) : NSPoint(x: w.midX, y: w.maxY - 7)
}

func floating(_ size: NSSize) -> NSPanel {
    let p = NSPanel(contentRect: NSRect(origin: .zero, size: size), styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
    p.isOpaque = false
    p.backgroundColor = .clear
    p.hasShadow = false
    p.level = .floating
    p.canHide = false          // stays when the main window hands focus back
    p.hidesOnDeactivate = false
    p.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
    return p
}

final class Clickable: NSView {
    var click: () -> Void = {}
    var hover: (Bool) -> Void = { _ in }
    var context: (() -> NSMenu)?
    override func rightMouseDown(with event: NSEvent) { if let m = context?() { NSMenu.popUpContextMenu(m, with: event, for: self) } }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) { click() }
    override func updateTrackingAreas() {
        trackingAreas.forEach(removeTrackingArea)
        addTrackingArea(NSTrackingArea(rect: bounds, options: [.mouseEnteredAndExited, .activeAlways], owner: self))
    }
    override func mouseEntered(with event: NSEvent) { hover(true) }
    override func mouseExited(with event: NSEvent) { hover(false) }
}

final class Orb: NSObject {
    let panel = floating(NSSize(width: 36, height: 36))
    private let view = Clickable(frame: NSRect(x: 0, y: 0, width: 36, height: 36))
    private let art = CALayer(), ring = CAShapeLayer(), dot = CAShapeLayer(), badge = CAShapeLayer()
    private var over = false
    var hovered: (Bool) -> Void = { _ in }
    var settings: () -> Void = {}
    init(open: @escaping () -> Void) {
        super.init()
        view.wantsLayer = true
        art.frame = view.bounds
        ring.path = CGPath(ellipseIn: CGRect(x: 10.75, y: 10.75, width: 14.5, height: 14.5), transform: nil)
        ring.fillColor = nil
        ring.lineWidth = 1.5
        dot.path = CGPath(ellipseIn: CGRect(x: 15, y: 15, width: 6, height: 6), transform: nil)
        badge.path = CGPath(ellipseIn: CGRect(x: 23, y: 23, width: 6, height: 6), transform: nil)
        badge.fillColor = NSColor(red: 1, green: 0.22, blue: 0.37, alpha: 1).cgColor
        badge.isHidden = true
        for layer in [ring, dot] {
            layer.shadowColor = NSColor.white.cgColor
            layer.shadowOffset = .zero
            layer.shadowRadius = 3
        }
        art.addSublayer(ring)
        art.addSublayer(dot)
        art.addSublayer(badge)
        view.layer?.addSublayer(art)
        view.toolTip = "Visualogical"
        view.click = open
        view.hover = { [weak self] on in
            self?.over = on
            if on { self?.badge.isHidden = true }
            self?.paint()
            self?.hovered(on)
        }
        view.context = { [weak self] in
            let m = NSMenu()
            let item = NSMenuItem(title: "Visualogical Settings…", action: #selector(Orb.openSettings), keyEquivalent: "")
            item.target = self
            m.addItem(item)
            return m
        }
        panel.contentView = view
        panel.ignoresMouseEvents = false   // said out loud so the spot still answers while it is invisible
        paint()
    }
    @objc func openSettings() { settings() }
    func mark(drive: Bool = false) {
        badge.fillColor = (drive ? NSColor(red: 0.25, green: 0.65, blue: 1, alpha: 1) : NSColor(red: 1, green: 0.22, blue: 0.37, alpha: 1)).cgColor
        badge.isHidden = false
        paint()
    }
    private func paint() {
        let ink = NSColor(white: over ? 1 : 0.74, alpha: 1).cgColor
        ring.strokeColor = ink
        dot.fillColor = ink
        for layer in [ring, dot] { layer.shadowOpacity = over ? 0.55 : 0.18 }
        art.opacity = Pref.orb == "hover" && !over && badge.isHidden ? 0 : 1
    }
    func place(_ visible: Bool) {
        guard visible, Pref.orb != "off", let spot = orbSpot() else { panel.orderOut(nil); return }
        panel.setFrameOrigin(NSPoint(x: spot.x - 18, y: spot.y - 18))
        paint()
        panel.orderFrontRegardless()
    }
}

/// Watches ~/Projects through the system's file events (no polling) and shows what was just made.
final class FreshTray {
    private var stream: FSEventStreamRef?
    private var waiting: [String] = []
    private var shownAt = Date.distantPast
    private var panel: NSPanel?
    private var leaving: DispatchWorkItem?
    var allowed: () -> Bool = { false }
    var openDay: () -> Void = {}
    var arrived: () -> Void = {}
    var filming: () -> Bool = { false }
    private func safe(_ path: String) -> Bool {
        if !filming() { return true }
        let list = (try? String(contentsOfFile: NSHomeDirectory() + "/.config/work-timeline/showcase.txt", encoding: .utf8)) ?? ""
        let allowed = Set(list.split(separator: "\n").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty && !$0.hasPrefix("#") })
        return path.dropFirst(root.count + 1).split(separator: "/").prefix(2).contains { allowed.contains(String($0)) }
    }
    private var recent: [String] { get { Pref.store.stringArray(forKey: "recent") ?? [] } set { Pref.store.set(newValue, forKey: "recent") } }
    private let root = NSHomeDirectory() + "/Projects"
    private let skip = try! NSRegularExpression(pattern: "/(frames?|thumbs?|sprites?|tiles?|textures?|node_modules|public/assets|assets/ui|coverage|__snapshots__|test-results|fixtures|nsfw|vault|private|secrets|build|dist|\\.[^/]+)/", options: [.caseInsensitive])
    private let kinds: Set<String> = ["png", "jpg", "jpeg", "gif", "webp", "mp4", "mov", "webm"]

    func start() {
        var context = FSEventStreamContext(version: 0, info: Unmanaged.passUnretained(self).toOpaque(), retain: nil, release: nil, copyDescription: nil)
        let callback: FSEventStreamCallback = { _, info, count, paths, flags, _ in
            guard let info = info, let list = unsafeBitCast(paths, to: NSArray.self) as? [String] else { return }
            let tray = Unmanaged<FreshTray>.fromOpaque(info).takeUnretainedValue()
            for i in 0..<min(count, 400) where flags[i] & UInt32(kFSEventStreamEventFlagItemCreated | kFSEventStreamEventFlagItemRenamed) != 0 { tray.saw(list[i]) }
            tray.maybeShow()
        }
        stream = FSEventStreamCreate(nil, callback, &context, [root] as CFArray, FSEventStreamEventId(kFSEventStreamEventIdSinceNow), 3.0,
                                     UInt32(kFSEventStreamCreateFlagUseCFTypes | kFSEventStreamCreateFlagFileEvents))
        guard let s = stream else { return }
        FSEventStreamSetDispatchQueue(s, .main)
        FSEventStreamStart(s)
    }

    private func saw(_ path: String) {
        guard kinds.contains((path as NSString).pathExtension.lowercased()),
              skip.firstMatch(in: path, range: NSRange(location: 0, length: (path as NSString).length)) == nil,
              let a = try? FileManager.default.attributesOfItem(atPath: path),
              (a[.size] as? Int ?? 0) > 6_000, let made = a[.modificationDate] as? Date, made.timeIntervalSinceNow > -30 else { return }
        waiting.removeAll { $0 == path }
        waiting.append(path)
        if waiting.count > 60 { waiting.removeFirst(waiting.count - 60) }
    }

    private func maybeShow() {
        guard !waiting.isEmpty, Pref.renders != "off" else { waiting.removeAll(); return }
        waiting = waiting.filter(safe)
        if waiting.isEmpty { return }
        recent = Array((waiting.reversed() + recent.filter { !waiting.contains($0) }).prefix(4))
        let total = waiting.count
        waiting.removeAll()
        arrived()   // a pink dot on the orb
        guard Pref.renders == "popup", allowed(), shownAt.timeIntervalSinceNow < -20, let rex = rexWindow() else { return }
        shownAt = Date()
        show(recent, total: total, over: rex)
        later(Double(Pref.stay))
    }

    /// Hovering the orb shows the last renders; moving away puts them back.
    func peek(_ on: Bool) {
        if !on { if panel != nil { later(0.6) }; return }
        leaving?.cancel()
        let files = recent.filter { FileManager.default.fileExists(atPath: $0) && safe($0) }
        guard panel == nil, Pref.renders != "off", allowed(), !files.isEmpty, let rex = rexWindow() else { return }
        show(files, total: files.count, over: rex)
    }

    private func show(_ files: [String], total: Int, over rex: NSRect) {
        dismiss(animated: false)
        let tile: CGFloat = 132, gap: CGFloat = 8
        let width = max(CGFloat(files.count) * (tile + gap) + gap, 250), height: CGFloat = 132
        let p = floating(NSSize(width: width, height: height))
        p.hasShadow = true
        let body = Clickable(frame: NSRect(x: 0, y: 0, width: width, height: height))
        body.wantsLayer = true
        body.layer?.backgroundColor = NSColor(white: 0.05, alpha: 0.97).cgColor
        body.layer?.cornerRadius = 16
        body.layer?.borderWidth = 1
        body.layer?.borderColor = NSColor(white: 1, alpha: 0.14).cgColor
        body.click = { [weak self] in self?.dismiss(animated: true); self?.openDay() }
        body.hover = { [weak self] on in on ? self?.leaving?.cancel() : self?.later(0.8) }
        let project = files[0].dropFirst(root.count + 1).split(separator: "/").dropFirst().first.map(String.init) ?? "Projects"
        let title = NSTextField(labelWithString: total == 1 ? "New in \(project)" : "\(total) renders, latest in \(project)")
        title.font = .systemFont(ofSize: 12, weight: .semibold)
        title.textColor = .white
        title.frame = NSRect(x: gap + 4, y: height - 24, width: width - 24, height: 16)
        body.addSubview(title)
        let close = Clickable(frame: NSRect(x: width - 30, y: height - 28, width: 24, height: 22))
        let mark = NSTextField(labelWithString: "×")
        mark.font = .systemFont(ofSize: 15, weight: .medium)
        mark.textColor = NSColor(white: 0.7, alpha: 1)
        mark.frame = NSRect(x: 7, y: 2, width: 14, height: 18)
        close.addSubview(mark)
        close.click = { [weak self] in self?.dismiss(animated: true) }
        close.hover = body.hover
        body.addSubview(close)
        for (i, file) in files.enumerated() {
            let image = Clickable(frame: NSRect(x: gap + CGFloat(i) * (tile + gap), y: gap, width: files.count == 1 ? width - gap * 2 : tile, height: 94))
            image.wantsLayer = true
            image.layer?.backgroundColor = NSColor(white: 0.12, alpha: 1).cgColor
            image.layer?.cornerRadius = 10
            image.layer?.masksToBounds = true
            image.layer?.contentsGravity = .resizeAspectFill
            image.toolTip = (file as NSString).lastPathComponent
            image.click = { NSWorkspace.shared.open(URL(fileURLWithPath: file)) }
            image.hover = body.hover
            let request = QLThumbnailGenerator.Request(fileAt: URL(fileURLWithPath: file), size: CGSize(width: 264, height: 188), scale: 2, representationTypes: .thumbnail)
            QLThumbnailGenerator.shared.generateBestRepresentation(for: request) { rep, _ in
                guard let cg = rep?.cgImage else { return }
                DispatchQueue.main.async { image.layer?.contents = cg }
            }
            body.addSubview(image)
        }
        p.contentView = body
        let home = NSPoint(x: rex.minX + 14, y: rex.minY + 50)   // just above the orb
        p.setFrameOrigin(NSPoint(x: home.x, y: home.y - 24))
        p.alphaValue = 0
        p.orderFrontRegardless()
        NSAnimationContext.runAnimationGroup { m in
            m.duration = 0.28
            m.timingFunction = CAMediaTimingFunction(controlPoints: 0.2, 1.15, 0.3, 1)
            p.animator().setFrame(NSRect(origin: home, size: p.frame.size), display: true)
            p.animator().alphaValue = 1
        }
        panel = p
    }

    private func later(_ seconds: Double) {
        leaving?.cancel()
        let work = DispatchWorkItem { [weak self] in self?.dismiss(animated: true) }
        leaving = work
        DispatchQueue.main.asyncAfter(deadline: .now() + seconds, execute: work)
    }

    /// Gone means released: nothing of the tray stays in memory between renders.
    func dismiss(animated: Bool) {
        leaving?.cancel()
        guard let p = panel else { return }
        panel = nil
        if !animated { p.orderOut(nil); return }
        NSAnimationContext.runAnimationGroup({ m in m.duration = 0.2; p.animator().alphaValue = 0 }, completionHandler: { p.orderOut(nil) })
    }
}

/// A drive was plugged in: its icon and name appear above the orb; clicking opens it as picture stacks. Read only.
final class DriveTray {
    private var panel: NSPanel?
    private var leaving: DispatchWorkItem?
    var open: (String) -> Void = { _ in }
    var gone: (String) -> Void = { _ in }
    var arrived: () -> Void = {}
    var allowed: () -> Bool = { false }

    func start() {
        let center = NSWorkspace.shared.notificationCenter
        center.addObserver(forName: NSWorkspace.didMountNotification, object: nil, queue: .main) { [weak self] n in
            guard let url = n.userInfo?[NSWorkspace.volumeURLUserInfoKey] as? URL, let self = self else { return }
            let path = url.path
            guard path.hasPrefix("/Volumes/"), let v = try? url.resourceValues(forKeys: [.volumeIsLocalKey, .volumeAvailableCapacityKey, .volumeNameKey]),
                  v.volumeIsLocal == true, (v.volumeName ?? "") != "Recovery", !(v.volumeName ?? "").hasPrefix("Time Machine") else { return }
            self.arrived()
            if self.allowed() { self.show(path: path, name: v.volumeName ?? url.lastPathComponent, free: v.volumeAvailableCapacity) }
        }
        center.addObserver(forName: NSWorkspace.didUnmountNotification, object: nil, queue: .main) { [weak self] n in
            if let url = n.userInfo?[NSWorkspace.volumeURLUserInfoKey] as? URL { self?.dismiss(); self?.gone(url.path) }
        }
    }

    func show(path: String, name: String, free: Int?) {
        dismiss()
        guard let rex = rexWindow() else { return }
        let width: CGFloat = 300, height: CGFloat = 68
        let p = floating(NSSize(width: width, height: height))
        p.hasShadow = true
        let body = Clickable(frame: NSRect(x: 0, y: 0, width: width, height: height))
        body.wantsLayer = true
        body.layer?.backgroundColor = NSColor(white: 0.05, alpha: 0.97).cgColor
        body.layer?.cornerRadius = 16
        body.layer?.borderWidth = 1
        body.layer?.borderColor = NSColor(white: 1, alpha: 0.14).cgColor
        body.click = { [weak self] in self?.dismiss(); self?.open(path) }
        body.hover = { [weak self] on in on ? self?.leaving?.cancel() : self?.later(2) }
        let icon = NSImageView(frame: NSRect(x: 12, y: 12, width: 44, height: 44))
        icon.image = NSWorkspace.shared.icon(forFile: path)
        body.addSubview(icon)
        let title = NSTextField(labelWithString: name)
        title.font = .systemFont(ofSize: 13, weight: .semibold)
        title.textColor = .white
        title.lineBreakMode = .byTruncatingTail
        title.frame = NSRect(x: 66, y: 36, width: width - 78, height: 18)
        body.addSubview(title)
        let gb = free.map { $0 >= 1_000_000_000_000 ? String(format: "%.1f TB", Double($0) / 1e12) : "\($0 / 1_000_000_000) GB" } ?? ""
        let sub = NSTextField(labelWithString: "Plugged in" + (gb.isEmpty ? "" : ", \(gb) free") + ". Click to see it.")
        sub.font = .systemFont(ofSize: 11)
        sub.textColor = NSColor(white: 0.65, alpha: 1)
        sub.frame = NSRect(x: 66, y: 16, width: width - 78, height: 16)
        body.addSubview(sub)
        p.contentView = body
        let home = NSPoint(x: rex.minX + 14, y: rex.minY + 50)
        p.setFrameOrigin(NSPoint(x: home.x, y: home.y - 24))
        p.alphaValue = 0
        p.orderFrontRegardless()
        NSAnimationContext.runAnimationGroup { m in
            m.duration = 0.28
            m.timingFunction = CAMediaTimingFunction(controlPoints: 0.2, 1.15, 0.3, 1)
            p.animator().setFrame(NSRect(origin: home, size: p.frame.size), display: true)
            p.animator().alphaValue = 1
        }
        panel = p
        later(12)
    }

    private func later(_ seconds: Double) {
        leaving?.cancel()
        let work = DispatchWorkItem { [weak self] in self?.dismiss() }
        leaving = work
        DispatchQueue.main.asyncAfter(deadline: .now() + seconds, execute: work)
    }

    func dismiss() {
        leaving?.cancel()
        guard let p = panel else { return }
        panel = nil
        NSAnimationContext.runAnimationGroup({ m in m.duration = 0.2; p.animator().alphaValue = 0 }, completionHandler: { p.orderOut(nil) })
    }
}
