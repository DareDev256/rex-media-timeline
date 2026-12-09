// Visualogical: the local page in a real floating Mac window. Run it again to tuck it away or bring it back.
//   Visualogical [url]                 show, or toggle the one already running
//   Visualogical url --snapshot out.png   draw off screen, save a picture, quit (never takes focus)
import Cocoa
import WebKit
import Carbon

// Messages between copies of the app are named after the bundle id, which lives in mac/build.sh.
let toggleName = Notification.Name((Bundle.main.bundleIdentifier ?? "visualogical") + ".toggle")
let arguments = Array(CommandLine.arguments.dropFirst())
let address = arguments.first { $0.hasPrefix("http://127.0.0.1") } ?? "http://127.0.0.1:47831/"
let snapshot = arguments.firstIndex(of: "--snapshot").flatMap { $0 + 1 < arguments.count ? arguments[$0 + 1] : nil }

if arguments.contains("--preview") {
    DistributedNotificationCenter.default().postNotificationName(toggleName, object: "preview", userInfo: nil, deliverImmediately: true)
    exit(0)
}

if snapshot == nil {
    let others = NSRunningApplication.runningApplications(withBundleIdentifier: Bundle.main.bundleIdentifier ?? "")
        .filter { $0.processIdentifier != getpid() }
    if !others.isEmpty {
        if arguments.contains("--morning") { exit(0) }
        DistributedNotificationCenter.default().postNotificationName(toggleName, object: address, userInfo: nil, deliverImmediately: true)
        exit(0)
    }
}

final class Panel: NSPanel {
    override var canBecomeKey: Bool { true }
    // macOS pulls titled windows back onto the screen; the picture test must stay off it.
    override func constrainFrameRect(_ rect: NSRect, to screen: NSScreen?) -> NSRect { snapshot == nil ? super.constrainFrameRect(rect, to: screen) : rect }
}

final class App: NSObject, NSApplicationDelegate, NSWindowDelegate, WKUIDelegate, WKNavigationDelegate, WKScriptMessageHandler {
    var panel: Panel!
    var web: WKWebView!
    var card: NSView!
    var showing = false
    var orb: Orb!
    let tray = FreshTray()
    let drives = DriveTray()
    var follow: Timer?
    var statusItem: NSStatusItem?
    var current = address

    func applicationDidFinishLaunching(_ note: Notification) {
        let screen = (NSScreen.main ?? NSScreen.screens[0]).visibleFrame
        // Opens about two thirds of the screen, centred; after that the window keeps the size and place it was left at.
        let w = screen.width * 0.68, h = screen.height * 0.76
        let frame = NSRect(x: screen.midX - w / 2, y: screen.midY - h / 2, width: w, height: h)
        panel = Panel(contentRect: frame, styleMask: [.borderless, .resizable], backing: .buffered, defer: false)
        panel.minSize = NSSize(width: 720, height: 460)
        if snapshot == nil, let saved = UserDefaults.standard.string(forKey: "window.frame") {
            let r = NSRectFromString(saved)
            let onScreen = NSScreen.screens.contains { $0.visibleFrame.intersection(r).width > 240 && $0.visibleFrame.intersection(r).height > 160 }
            if r.width >= 720, r.height >= 460, onScreen { panel.setFrame(r, display: false) }
        }
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
        panel.isMovableByWindowBackground = false
        panel.level = .floating
        panel.hidesOnDeactivate = false
        panel.collectionBehavior = [.moveToActiveSpace, .fullScreenAuxiliary]
        panel.delegate = self
        let config = WKWebViewConfiguration()
        config.mediaTypesRequiringUserActionForPlayback = []
        config.userContentController.add(self, name: "win")
        card = NSView(frame: panel.contentView!.bounds)
        card.autoresizingMask = [.width, .height]
        card.wantsLayer = true
        card.layer?.backgroundColor = NSColor.black.cgColor
        card.layer?.cornerRadius = 18
        card.layer?.masksToBounds = true
        panel.contentView!.wantsLayer = true
        panel.contentView!.addSubview(card)
        web = WKWebView(frame: card.bounds, configuration: config)
        web.autoresizingMask = [.width, .height]
        web.uiDelegate = self
        web.navigationDelegate = self
        web.underPageBackgroundColor = .black
        card.addSubview(web)
        load()
        if let out = snapshot {
            panel.setFrameOrigin(NSPoint(x: -30000, y: -30000))
            panel.alphaValue = 0
            panel.ignoresMouseEvents = true
            panel.orderFrontRegardless()
            if let at = arguments.firstIndex(of: "--eval"), at + 1 < arguments.count { DispatchQueue.main.asyncAfter(deadline: .now() + 4) { self.web.evaluateJavaScript(arguments[at + 1], completionHandler: nil) } }
            // Fades do not advance in a window that is not visible, so the test turns them off.
            DispatchQueue.main.asyncAfter(deadline: .now() + 3) { self.web.evaluateJavaScript("document.head.insertAdjacentHTML('beforeend','<style>*{transition:none!important}</style>')", completionHandler: nil) }
            DispatchQueue.main.asyncAfter(deadline: .now() + 9) {
                self.web.evaluateJavaScript("JSON.stringify({width:innerWidth,height:innerHeight,x:Math.round(cam.x),y:Math.round(cam.y),world:WW,day:dayAt()})") { value, _ in print(value as? String ?? "no page state") }
                self.web.takeSnapshot(with: nil) { image, error in
                    guard let tiff = image?.tiffRepresentation, let png = NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]) else {
                        FileHandle.standardError.write(Data("no picture: \(String(describing: error))\n".utf8)); exit(1)
                    }
                    do { try png.write(to: URL(fileURLWithPath: out)) } catch { exit(1) }
                    exit(0)
                }
            }
            return
        }
        DistributedNotificationCenter.default().addObserver(forName: toggleName, object: nil, queue: .main) { note in
            if note.object as? String == "preview" { self.showing ? self.hide() : self.show(activate: false) }
            else if let next = note.object as? String, next.hasPrefix("http://127.0.0.1"), next != self.current {
                self.current = next
                self.load()
                self.show()
            } else { self.showing ? self.hide() : self.show() }
        }
        // The first time Rex comes forward each day, Visualogical opens over it. A day starts at 5 am.
        NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.didActivateApplicationNotification, object: nil, queue: .main) { note in
            let came = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication
            if came?.bundleIdentifier == rexBundle { self.greet() }
            if came?.processIdentifier != getpid() { self.watchRex(came?.bundleIdentifier == rexBundle) }
        }
        orb = Orb { [weak self] in self?.show() }
        // A menu bar icon (top right) that opens or tucks the window, so there is always something to click.
        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        item.button?.image = Self.menuBarMark()
        item.button?.target = self
        item.button?.action = #selector(toggleFromIcon(_:))
        item.button?.toolTip = "Visualogical (Control Option V)"
        statusItem = item
        // Control Option V works from any app, including while the window is tucked away.
        installHotKey()
        orb.hovered = { [weak self] on in self?.tray.peek(on) }
        orb.settings = { [weak self] in self?.settings(nil) }
        tray.arrived = { [weak self] in self?.orb.mark() }
        tray.filming = { [weak self] in self?.current.contains(":47832") ?? false }
        tray.allowed = { [weak self] in self.map { !$0.showing && NSWorkspace.shared.frontmostApplication?.bundleIdentifier == rexBundle } ?? false }
        tray.openDay = { [weak self] in self?.show(); self?.web.evaluateJavaScript("window.setMode && setMode('day')", completionHandler: nil) }
        tray.start()
        drives.arrived = { [weak self] in self?.orb.mark(drive: true) }
        drives.allowed = { [weak self] in self.map { !$0.showing && !$0.current.contains(":47832") && NSWorkspace.shared.frontmostApplication?.bundleIdentifier == rexBundle } ?? false }
        drives.open = { [weak self] path in self?.openDrive(path) }
        drives.gone = { [weak self] path in
            guard let self = self, self.current.removingPercentEncoding?.contains("drive=" + path) == true else { return }
            self.current = address
            self.load()
        }
        drives.start()
        watchRex(NSWorkspace.shared.frontmostApplication?.bundleIdentifier == rexBundle)
        if !arguments.contains("--morning") { show(activate: !arguments.contains("--quiet")) }
    }

    func watchRex(_ front: Bool) {
        follow?.invalidate()
        follow = nil
        orb.place(front && !showing)
        if !front { tray.dismiss(animated: true); return }
        let t = Timer.scheduledTimer(withTimeInterval: 0.8, repeats: true) { [weak self] _ in
            guard let self = self else { return }
            self.orb.place(!self.showing)
        }
        t.tolerance = 0.3
        follow = t
    }

    func today() -> String {
        let f = DateFormatter()
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: Date().addingTimeInterval(-5 * 3600))
    }

    func greet() {
        if !Pref.greet || showing || UserDefaults.standard.string(forKey: "greeted") == today() { return }
        UserDefaults.standard.set(today(), forKey: "greeted")
        load()
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.7) { self.show() }
    }

    func openDrive(_ path: String) {
        let q = path.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? path
        current = (address.components(separatedBy: "?").first ?? address) + "?drive=" + q
        load()
        show()
    }

    func load() { web.load(URLRequest(url: URL(string: current)!)) }

    // The card grows out of its middle on a spring (about Rex's own 430 ms) while the window fades in.
    // Only the layer is scaled, so the page is not laid out again during the motion.
    func scaled(_ k: CGFloat) -> CATransform3D {
        let w = card.bounds.width, h = card.bounds.height
        return CATransform3DConcat(CATransform3DMakeScale(k, k, 1), CATransform3DMakeTranslation(w * (1 - k) / 2, h * (1 - k) / 2, 0))
    }

    func move(from: CATransform3D, to: CATransform3D, spring: Bool) {
        let motion: CABasicAnimation
        if spring {
            let s = CASpringAnimation(keyPath: "transform")
            s.mass = 1; s.stiffness = 260; s.damping = 22
            s.duration = s.settlingDuration
            motion = s
        } else {
            motion = CABasicAnimation(keyPath: "transform")
            motion.duration = 0.18
            motion.timingFunction = CAMediaTimingFunction(name: .easeIn)
        }
        motion.fromValue = NSValue(caTransform3D: from)
        motion.toValue = NSValue(caTransform3D: to)
        card.layer?.add(motion, forKey: "move")
    }

    func show(activate: Bool = true) {
        showing = true
        UserDefaults.standard.set(today(), forKey: "greeted")
        orb?.place(false)
        tray.dismiss(animated: false)
        panel.alphaValue = 0
        if activate { NSApp.activate(ignoringOtherApps: true); panel.makeKeyAndOrderFront(nil); panel.makeFirstResponder(web) }
        else { NSApp.unhideWithoutActivation(); panel.orderFrontRegardless() }
        move(from: scaled(0.84), to: CATransform3DIdentity, spring: true)
        NSAnimationContext.runAnimationGroup { fade in
            fade.duration = 0.16
            panel.animator().alphaValue = 1
        }
        web.evaluateJavaScript("window.fresh && fresh(); window.arrive && arrive()", completionHandler: nil)
    }

    // Close and minimise are one motion: the window shrinks into the orb and Rex gets the keyboard back.
    func hide() {
        showing = false
        let k: CGFloat = 0.05
        let spot = orbSpot() ?? NSPoint(x: panel.frame.minX, y: panel.frame.minY)
        let into = CATransform3DConcat(CATransform3DMakeScale(k, k, 1), CATransform3DMakeTranslation(spot.x - panel.frame.minX - card.bounds.width * k / 2, spot.y - panel.frame.minY - card.bounds.height * k / 2, 0))
        move(from: CATransform3DIdentity, to: into, spring: false)
        NSAnimationContext.runAnimationGroup({ fade in
            fade.duration = 0.2
            fade.timingFunction = CAMediaTimingFunction(name: .easeIn)
            panel.animator().alphaValue = 0
        }, completionHandler: {
            if self.showing { return }
            self.web.evaluateJavaScript("window.leave && leave()", completionHandler: nil)
            self.panel.orderOut(nil)
            NSApp.hide(nil)
            self.watchRex(NSRunningApplication.runningApplications(withBundleIdentifier: rexBundle).first != nil)
        })
    }

    // A photo frame over a timeline rail with a playhead, drawn in one colour so the menu bar tints it for light and dark.
    static func menuBarMark() -> NSImage {
        let img = NSImage(size: NSSize(width: 18, height: 18), flipped: false) { _ in
            NSColor.black.setStroke(); NSColor.black.setFill()
            let frame = NSBezierPath(roundedRect: NSRect(x: 1.5, y: 5.5, width: 15, height: 11), xRadius: 2.6, yRadius: 2.6)
            frame.lineWidth = 1.5; frame.stroke()
            let hills = NSBezierPath()
            hills.move(to: NSPoint(x: 3.6, y: 7.6)); hills.line(to: NSPoint(x: 7.2, y: 11.6)); hills.line(to: NSPoint(x: 9.6, y: 9.2))
            hills.line(to: NSPoint(x: 11.2, y: 10.8)); hills.line(to: NSPoint(x: 14.4, y: 7.6))
            hills.lineWidth = 1.3; hills.lineJoinStyle = .round; hills.lineCapStyle = .round; hills.stroke()
            NSBezierPath(ovalIn: NSRect(x: 11.4, y: 12.2, width: 2.2, height: 2.2)).fill()
            let rail = NSBezierPath(); rail.move(to: NSPoint(x: 2, y: 2.6)); rail.line(to: NSPoint(x: 16, y: 2.6))
            rail.lineWidth = 1.2; rail.lineCapStyle = .round; rail.stroke()
            let head = NSBezierPath(); head.move(to: NSPoint(x: 11, y: 1)); head.line(to: NSPoint(x: 11, y: 4.2))
            head.lineWidth = 1.6; head.lineCapStyle = .round; head.stroke()
            return true
        }
        img.isTemplate = true
        return img
    }
    @objc func shrink(_ sender: Any?) { hide() }
    @objc func toggleFromIcon(_ sender: Any?) { showing ? hide() : show() }
    func installHotKey() {
        var spec = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
        InstallEventHandler(GetApplicationEventTarget(), { _, _, _ in
            DispatchQueue.main.async { if let app = NSApp.delegate as? App { app.showing ? app.hide() : app.show() } }
            return noErr
        }, 1, &spec, nil, nil)
        var ref: EventHotKeyRef?
        RegisterEventHotKey(UInt32(kVK_ANSI_V), UInt32(controlKey | optionKey), EventHotKeyID(signature: OSType(0x5649_5355), id: 1), GetApplicationEventTarget(), 0, &ref)
    }
    @objc func tuck(_ sender: Any?) { hide() }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        switch message.body as? String {
        case "min": hide()
        case "film": relaunch(current.contains(":47832") ? "" : "showcase")
        case "prefs": sendPrefs()
        case let set? where set.hasPrefix("set:"):
            let part = set.split(separator: ":").map(String.init)
            if part.count == 3 { Pref.set(part[1], part[2]); tray.dismiss(animated: false); sendPrefs() }
        case "close": hide()
        case "home": current = address; load()
        case "pick":
            let ask = NSOpenPanel()
            ask.canChooseDirectories = true
            ask.canChooseFiles = false
            ask.prompt = "Show this folder"
            ask.level = .floating
            if ask.runModal() == .OK, let url = ask.url { openDrive(url.path) }
        case "drag": if let event = NSApp.currentEvent { panel.performDrag(with: event) }
        default: break
        }
    }
    func sendPrefs() { web.evaluateJavaScript("window.prefs && prefs(\(Pref.json))", completionHandler: nil) }
    @objc func settings(_ sender: Any?) {
        if !showing { show() }
        web.evaluateJavaScript("window.openSettings && openSettings()", completionHandler: nil)
    }

    // The launcher starts the right server, then tells this window to load it.
    // mac/build.sh writes the checkout's folder into Info.plist as VisualogicalHome.
    func relaunch(_ mode: String) {
        guard let home = Bundle.main.object(forInfoDictionaryKey: "VisualogicalHome") as? String else { return }
        let run = Process()
        run.executableURL = URL(fileURLWithPath: home + "/timeline")
        run.arguments = [mode]
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "\(NSHomeDirectory())/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        run.environment = env
        try? run.run()
    }

    func windowShouldClose(_ sender: NSWindow) -> Bool { hide(); return false }
    // The window comes back at the size and place it was left at, also after a restart.
    func remember() { if snapshot == nil, showing { UserDefaults.standard.set(NSStringFromRect(panel.frame), forKey: "window.frame") } }
    func windowDidMove(_ note: Notification) { remember() }
    func windowDidEndLiveResize(_ note: Notification) { remember() }

    // Only this app's own page loads inside the window; anything else goes to the browser.
    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration, for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url, url.scheme == "http" || url.scheme == "https" { NSWorkspace.shared.open(url) }
        return nil
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        let url = action.request.url
        if action.targetFrame?.isMainFrame == true, let url = url, url.host != "127.0.0.1" {
            if url.scheme == "http" || url.scheme == "https" { NSWorkspace.shared.open(url) }
            decisionHandler(.cancel)
        } else { decisionHandler(.allow) }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { self.load() }
    }
}

let app = NSApplication.shared
let delegate = App()
app.delegate = delegate
app.setActivationPolicy(.accessory)

let menu = NSMenu()
func submenu(_ title: String, _ items: [(String, Selector, String)]) {
    let holder = NSMenuItem()
    let list = NSMenu(title: title)
    for (name, action, key) in items { list.addItem(withTitle: name, action: action, keyEquivalent: key) }
    holder.submenu = list
    menu.addItem(holder)
}
submenu("Visualogical", [("Settings…", #selector(App.settings(_:)), ","), ("Minimise", #selector(App.shrink(_:)), "m"), ("Tuck Away", #selector(App.tuck(_:)), "w"), ("Quit", #selector(NSApplication.terminate(_:)), "q")])
submenu("Edit", [("Copy", #selector(NSText.copy(_:)), "c"), ("Paste", #selector(NSText.paste(_:)), "v"), ("Cut", #selector(NSText.cut(_:)), "x"), ("Select All", #selector(NSText.selectAll(_:)), "a")])
app.mainMenu = menu
app.run()
