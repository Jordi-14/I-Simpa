import Cocoa
import WebKit

func json(_ value: Any) -> String {
  String(
    data: try! JSONSerialization.data(
      withJSONObject: value, options: [.fragmentsAllowed, .sortedKeys]), encoding: .utf8)!
}
#if DESKTOP_QA
  var qaAlertReplies: [Int] = []
  var qaAlertHistory: [[String: Any]] = []
#endif
func alert(_ title: String, _ detail: String, _ buttons: [String]) -> Int {
  #if DESKTOP_QA
    qaAlertHistory.append(["title": title, "detail": detail])
    if !qaAlertReplies.isEmpty { return qaAlertReplies.removeFirst() }
  #endif
  let a = NSAlert()
  a.messageText = title
  a.informativeText = detail
  buttons.forEach { a.addButton(withTitle: $0) }
  return a.runModal().rawValue - 1000
}
class DesktopWebView: WKWebView {
  var inputMode: String { UserDefaults.standard.string(forKey: "navigationDevice") ?? "automatic" }
  static func navigationMode(device: String, precise: Bool, shift: Bool) -> String {
    if shift { return "pan" }
    return device == "automatic" ? (precise ? "pan" : "zoom") : (device == "mouse" ? "zoom" : "pan")
  }
  override func scrollWheel(with event: NSEvent) {
    let p = convert(event.locationInWindow, from: nil)
    let y = isFlipped ? p.y : bounds.height - p.y
    let mode = Self.navigationMode(device: inputMode, precise: event.hasPreciseScrollingDeltas,
      shift: event.modifierFlags.contains(.shift))
    let d: [String: Any] = [
      "clientX": p.x, "clientY": y, "deltaX": event.scrollingDeltaX,
      "deltaY": event.scrollingDeltaY, "mode": mode,
    ]
    evaluateJavaScript("window.__isimpaNativeScroll?.(\(json(d)))") { [weak self] value, error in
      if value as? Bool != true { self?.ordinaryScroll(event) }
    }
  }
  override func magnify(with event: NSEvent) {
    let p = convert(event.locationInWindow, from: nil)
    let d: [String: Any] = [
      "clientX": p.x, "clientY": isFlipped ? p.y : bounds.height - p.y, "deltaX": 0,
      "deltaY": event.magnification * 25, "mode": "zoom",
    ]
    evaluateJavaScript("window.__isimpaNativeScroll?.(\(json(d)))", completionHandler: nil)
  }
  func ordinaryScroll(_ event: NSEvent) { super.scrollWheel(with: event) }
}
class Host: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate,
  WKScriptMessageHandler, NSWindowDelegate, WKDownloadDelegate, NSMenuItemValidation
{
  var splash: NSWindow?
  var mainWindow: NSWindow!
  var web: DesktopWebView!
  var windows: [NSWindow] = []
  var process: Process?
  var root: URL!
  var storage: URL!
  var base: URL!
  var ready: URL!
  var session: [String: Any] = [:]
  let hostToken = UUID().uuidString + UUID().uuidString
  var closingChildren = Set<ObjectIdentifier>()
  var stopping = false, closing = false, pendingFiles: [String: URL] = [:],
    launchFiles: [String] = [], pageReady = false
  var savePanel: NSSavePanel?
  var downloadHandlers: [ObjectIdentifier: URL] = [:]
  var menuDefinition = ""
  var commandEnabled: [String: Bool] = [:]
  var editingText = false
  var projectTitle = "I-Simpa"
  var panelTitles: [String: String] = [:]
  func applicationDidFinishLaunching(_ note: Notification) {
    root = Bundle.main.resourceURL!
    let env = ProcessInfo.processInfo.environment
    storage = URL(
      fileURLWithPath: env["ISIMPA_DESKTOP_STORAGE"]
        ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        .appendingPathComponent("I-Simpa Alpha").path, isDirectory: true)
    do {
      try FileManager.default.createDirectory(at: storage, withIntermediateDirectories: true)
      try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: storage.path)
    } catch { fatal(error) }
    NotificationCenter.default.addObserver(
      self, selector: #selector(screensChanged),
      name: NSApplication.didChangeScreenParametersNotification, object: nil)
    menu()
    showStartup()
    startService()
    #if DESKTOP_QA
      startQA()
    #endif
  }
  #if DESKTOP_QA
    var qaTimer: Timer?
    var qaSaveURL: URL?
    let qaStarted = Date()
    var qaReadySeconds: Double?
    var qaLastAction: [String: Any] = [:]
    func startQA() {
      guard let directory = ProcessInfo.processInfo.environment["ISIMPA_DESKTOP_QA"] else { return }
      let folder = URL(fileURLWithPath: directory)
      try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
      qaTimer = Timer.scheduledTimer(withTimeInterval: 0.15, repeats: true) { _ in
        guard self.web != nil else { return }
        let request = folder.appendingPathComponent("request.json")
        guard let data = try? Data(contentsOf: request),
          let d = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
          let id = d["id"] as? String
        else { return }
        try? FileManager.default.removeItem(at: request)
        let reply = folder.appendingPathComponent(id + ".json")
        func respond(_ value: Any) {
          try? Data(json(value).utf8).write(to: reply, options: .atomic)
        }
        switch d["op"] as? String {
        case "eval":
          ((d["child"] as? Bool == true ? self.windows.last?.contentView as? WKWebView : nil)
            ?? self.web!).callAsyncJavaScript(
              d["script"] as? String ?? "return null", arguments: [:], in: nil, in: .page
            ) { r in
              switch r {
              case .success(let value): respond(["ok": true, "value": value ?? NSNull()])
              case .failure(let e): respond(["ok": false, "error": e.localizedDescription])
              }
            }
        case "navigation":
          let mode = DesktopWebView.navigationMode(device: d["device"] as? String ?? "automatic",
            precise: d["precise"] as? Bool ?? true, shift: d["shift"] as? Bool ?? false)
          let payload: [String: Any] = ["clientX": d["x"] ?? 0, "clientY": d["y"] ?? 0,
            "deltaX": d["dx"] ?? 0, "deltaY": d["dy"] ?? 0, "mode": mode]
          self.web.evaluateJavaScript("window.__isimpaNativeScroll?.(\(json(payload)))") { value, error in
            respond(["ok": error == nil, "mode": mode, "handled": value as? Bool ?? false])
          }
        case "snapshot":
          let selectedView = d["child"] as? Bool == true ? self.windows.last?.contentView as? WKWebView : self.web
          selectedView?.takeSnapshot(with: nil) { image, error in
            if let image = image, let tiff = image.tiffRepresentation,
              let rep = NSBitmapImageRep(data: tiff),
              let png = rep.representation(using: .png, properties: [:])
            {
              try? png.write(to: folder.appendingPathComponent(id + ".png"))
              respond(["ok": true])
            } else {
              respond(["ok": false, "error": error?.localizedDescription ?? "No image"])
            }
          }
        case "menu":
          self.action(d["action"] as? String ?? "")
          respond(["ok": true])
        case "menu-inventory":
          let items = NSApp.mainMenu?.items.compactMap { root -> [String: Any]? in
            guard let menu = root.submenu else { return nil }
            menu.update()
            return ["title": root.title, "items": menu.items.compactMap { item -> [String: Any]? in
              guard let id = item.representedObject as? String else { return nil }
              return ["id": id, "title": item.title, "enabled": item.isEnabled]
            }]
          } ?? []
          respond(["ok": true, "value": items])
        case "native-menu":
          let id = d["action"] as? String ?? ""
          let menus = NSApp.mainMenu?.items.compactMap { $0.submenu } ?? []
          if let menu = menus.first(where: { $0.items.contains(where: { $0.representedObject as? String == id }) }),
            let index = menu.items.firstIndex(where: { $0.representedObject as? String == id }) {
            menu.update()
            if menu.items[index].isEnabled {
              menu.performActionForItem(at: index); respond(["ok": true])
            } else { respond(["ok": false, "error": "Native menu command is disabled: " + id]) }
          } else { respond(["ok": false, "error": "Native menu command is missing: " + id]) }
        case "open-file":
          if let path = d["path"] as? String { self.openTicket(URL(fileURLWithPath: path)) }
          respond(["ok": true])
        case "activate":
          NSApp.activate(ignoringOtherApps: true)
          (d["child"] as? Bool == true ? self.windows.last : self.mainWindow)?.makeKeyAndOrderFront(nil)
          respond(["ok": true])
        case "type-text":
          guard let window = NSApp.keyWindow, let value = d["text"] as? String else { respond(["ok": false]); return }
          for type in [NSEvent.EventType.keyDown, .keyUp] {
            if let event = NSEvent.keyEvent(with:type,location:.zero,modifierFlags:[],timestamp:ProcessInfo.processInfo.systemUptime,windowNumber:window.windowNumber,context:nil,characters:value,charactersIgnoringModifiers:value,isARepeat:false,keyCode:0) { NSApp.sendEvent(event) }
          }
          respond(["ok": true])
        case "move-to-screen":
          let index = d["screen"] as? Int ?? 0
          guard index >= 0, index < NSScreen.screens.count else { respond(["ok": false]); return }
          let window = d["child"] as? Bool == true ? self.windows.last : self.mainWindow
          if let window = window {
            let frame = NSScreen.screens[index].visibleFrame
            window.setFrameOrigin(NSPoint(x: frame.minX + 35, y: frame.maxY - min(frame.height,window.frame.height) - 35))
            if let name = window.identifier?.rawValue { window.saveFrame(usingName: name) }
            window.makeKeyAndOrderFront(nil); respond(["ok": true])
          } else { respond(["ok": false]) }
        case "minimize-main":
          self.mainWindow.performMiniaturize(nil); respond(["ok":true])
        case "restore-main":
          self.mainWindow.deminiaturize(nil); self.mainWindow.makeKeyAndOrderFront(nil); respond(["ok":true])
        case "recover-all-windows":
          let all = [self.mainWindow].compactMap { $0 } + self.windows
          all.forEach { $0.setFrameOrigin(NSPoint(x: -100000, y: -100000)) }
          self.screensChanged()
          respond(["ok": true,"value":all.allSatisfy { w in
            NSScreen.screens.contains { s in
              let title = NSRect(x:w.frame.minX,y:w.frame.maxY-30,width:w.frame.width,height:30)
              return s.visibleFrame.intersection(title).width > 120 && s.visibleFrame.intersection(title).height > 15
            }
          }])
        case "panel-save":
          if let p = self.savePanel, let path = d["path"] as? String {
            self.qaSaveURL = URL(fileURLWithPath: path)
            p.cancel(nil)
            respond(["ok": true])
          } else {
            respond(["ok": false])
          }
        case "panel-cancel":
          self.qaSaveURL = nil
          self.savePanel?.cancel(nil)
          respond(["ok": true])
        case "close":
          qaAlertReplies = d["replies"] as? [Int] ?? []
          respond(["ok": true])
          self.requestClose()
        case "alerts": respond(["ok": true, "value": qaAlertHistory])
        case "close-child":
          if let w = self.windows.last { w.performClose(nil) }
          respond(["ok": true])
        case "recover-window":
          self.mainWindow.setFrameOrigin(NSPoint(x: -100000, y: -100000))
          self.screensChanged()
          respond([
            "ok": true,
            "value": NSScreen.screens.contains {
              $0.visibleFrame.intersects(self.mainWindow.frame)
            },
          ])
        case "info":
          respond([
            "ok": true,
            "windows": NSApp.windows.map { ["title": $0.title, "visible": $0.isVisible,"id":$0.identifier?.rawValue ?? "main","frame":NSStringFromRect($0.frame),"screen":$0.screen?.localizedName ?? "","scale":$0.backingScaleFactor] as [String:Any] },
            "screens": NSScreen.screens.map { ["name":$0.localizedName,"frame":NSStringFromRect($0.visibleFrame),"scale":$0.backingScaleFactor] as [String:Any] },
            "ready": self.pageReady,
            "elapsedSeconds": Date().timeIntervalSince(self.qaStarted),
            "firstReadySeconds": self.qaReadySeconds ?? -1,
            "hostPID": ProcessInfo.processInfo.processIdentifier,
            "backendPID": self.process?.processIdentifier ?? 0,
            "lastAction": self.qaLastAction,
            "mainMiniaturized": self.mainWindow.isMiniaturized,
          ])
        default: respond(["ok": false])
        }
      }
      if let timer = qaTimer {
        RunLoop.main.add(timer, forMode: .common)
        RunLoop.main.add(timer, forMode: RunLoop.Mode("NSModalPanelRunLoopMode"))
      }
    }
  #endif
  func fatal(_ e: Error) {
    stopping = true
    _ = alert("I-Simpa could not start", e.localizedDescription, ["Close"])
    NSApp.terminate(nil)
  }
  func startService() {
    do {
      ready = storage.appendingPathComponent("host-ready.json")
      try? FileManager.default.removeItem(at: ready)
      let p = Process()
      p.executableURL = root.appendingPathComponent(
        "runtime/Python.framework/Versions/3.14/bin/python3.14")
      p.arguments = [
        root.appendingPathComponent("run_server.py").path, "--port", "0", "--storage",
        storage.appendingPathComponent("session").path, "--engine",
        root.appendingPathComponent("engines/spps/spps").path, "--mesher",
        root.appendingPathComponent("engines/tetgen/tetgen").path, "--frontend",
        ProcessInfo.processInfo.environment["ISIMPA_DESKTOP_FRONTEND"]
          ?? root.appendingPathComponent("frontend/index.html").path, "--ready-file", ready.path,
        "--host-pipe",
      ]
      var env = ProcessInfo.processInfo.environment
      env["PYTHONHOME"] = root.appendingPathComponent("runtime/Python.framework/Versions/3.14").path
      if env["SSL_CERT_FILE"] == nil {
        env["SSL_CERT_FILE"] = root.appendingPathComponent("runtime/Python.framework/Versions/3.14/etc/openssl/cert.pem").path
      }
      env["PYTHONPATH"] =
        root.appendingPathComponent("service").path + ":"
        + root.appendingPathComponent("python-deps").path
      env["PYTHONNOUSERSITE"] = "1"
      env["PYTHONDONTWRITEBYTECODE"] = "1"
      env["ISIMPA_DESKTOP_TOKEN"] = hostToken
      p.environment = env
      p.standardInput = Pipe()
      let log = storage.appendingPathComponent("desktop-service.log")
      FileManager.default.createFile(atPath: log.path, contents: nil)
      let handle = try FileHandle(forWritingTo: log)
      p.standardOutput = handle
      p.standardError = handle
      p.terminationHandler = { [weak self] p in
        DispatchQueue.main.async {
          guard let s = self, !s.stopping else { return }
          s.pageReady = false
          if alert(
            "Application service stopped",
            "Applied changes are checkpointed. Restart to recover them; uncommitted fields may need re-entry.",
            ["Restart and recover", "Close"]) == 0
          {
            s.startService()
          } else {
            s.stopping = true
            NSApp.terminate(nil)
          }
        }
      }
      process = p
      try p.run()
      pollReady(attempt: 0)
    } catch { fatal(error) }
  }
  func pollReady(attempt: Int) {
    if attempt == 0 { FileHandle.standardError.write(Data("Waiting for service\n".utf8)) }
    if let data = try? Data(contentsOf: ready),
      let value = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
      let port = value["port"] as? Int
    {
      session = value
      base = URL(string: "http://127.0.0.1:\(port)")!
      if web == nil {
        makeMain()
      } else {
        web.load(
          nativeRequest(
            base.appendingPathComponent("/").appending(queryItems: [
              URLQueryItem(name: "native", value: "1")
            ])))
      }
      return
    }
    if attempt > 1800 {
      fatal(
        NSError(
          domain: "I-Simpa", code: 1,
          userInfo: [
            NSLocalizedDescriptionKey:
              "The local service did not become ready. See \(storage.path)/desktop-service.log."
          ]))
      return
    }
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { self.pollReady(attempt: attempt + 1) }
  }
  func script() -> String {
    let prefs = UserDefaults.standard.dictionary(forKey: "webPreferences") ?? [:]
    return """
      (()=>{const pending=new Map();let sequence=0;
      window.__isimpaReply=(id,ok,value)=>{const p=pending.get(id);if(p){pending.delete(id);ok?p.resolve(value):p.reject(Error(value));}};
      const appKey=\(json(hostToken));const fetchOriginal=window.fetch.bind(window);window.fetch=(input,init={})=>{const url=new URL(input instanceof Request?input.url:input,location.href);if(url.origin===location.origin){const headers=new Headers(input instanceof Request?input.headers:{});new Headers(init.headers||{}).forEach((v,k)=>headers.set(k,v));headers.set('X-Isimpa-App-Token',appKey);init={...init,headers};}return fetchOriginal(input,init);};
      window.isimpaDesktop={panelWindows:1,request:(op,args={})=>new Promise((resolve,reject)=>{const id=++sequence;pending.set(id,{resolve,reject});window.webkit.messageHandlers.isimpa.postMessage({id,op,args});})};
      const reportEditing=()=>setTimeout(()=>window.isimpaDesktop.request('editing-context',{textEditing:!!document.activeElement?.closest('input,textarea,[contenteditable=true]')}).catch(()=>{}),0);document.addEventListener('focusin',reportEditing);document.addEventListener('focusout',reportEditing);window.addEventListener('focus',reportEditing);
      try{for(const [k,v]of Object.entries(\(json(prefs))))localStorage.setItem(k,v);const set=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){set.call(this,k,v);if(this===localStorage&&k.startsWith('isimpa'))window.isimpaDesktop.request('preferences',{key:k,value:String(v)}).catch(()=>{});};}catch{}
      try{Object.defineProperty(navigator,'clipboard',{value:{writeText:text=>window.isimpaDesktop.request('clipboard-text',{text})}});}catch{}
      window.__isimpaNativeScroll=d=>{const e=document.elementFromPoint(d.clientX,d.clientY);if(e?.tagName!=='CANVAS'||e.dataset.isimpaNavigation!=='true')return false;e.dispatchEvent(new CustomEvent('isimpa-native-wheel',{detail:d}));return true;};
      })();
      """
  }
  func configure(_ c: WKWebViewConfiguration) {
    c.preferences.javaScriptCanOpenWindowsAutomatically = true
    c.userContentController.add(self, name: "isimpa")
    c.userContentController.addUserScript(
      WKUserScript(source: script(), injectionTime: .atDocumentStart, forMainFrameOnly: true))
  }
  func view(_ c: WKWebViewConfiguration) -> DesktopWebView {
    let v = DesktopWebView(frame: .zero, configuration: c)
    v.uiDelegate = self
    v.navigationDelegate = self
    v.allowsMagnification = false
    if #available(macOS 13.3, *) { v.isInspectable = true }
    return v
  }
  func nativeRequest(_ url: URL) -> URLRequest {
    var r = URLRequest(url: url)
    r.setValue(hostToken, forHTTPHeaderField: "X-Isimpa-App-Token")
    return r
  }
  func showStartup() {
    let w = NSWindow(
      contentRect: NSRect(x: 0, y: 0, width: 650, height: 300),
      styleMask: [.titled, .miniaturizable], backing: .buffered, defer: false)
    w.isReleasedWhenClosed = false
    w.title = "I-Simpa Alpha"
    let label = NSTextField(labelWithString: "Opening your workspace…")
    let progress = NSProgressIndicator()
    progress.style = .spinning
    progress.startAnimation(nil)
    let stack = NSStackView(views: [progress, label])
    stack.orientation = .vertical
    stack.spacing = 18
    stack.translatesAutoresizingMaskIntoConstraints = false
    w.contentView!.addSubview(stack)
    NSLayoutConstraint.activate([
      stack.centerXAnchor.constraint(equalTo: w.contentView!.centerXAnchor),
      stack.centerYAnchor.constraint(equalTo: w.contentView!.centerYAnchor),
    ])
    w.center()
    w.makeKeyAndOrderFront(nil)
    splash = w
  }
  func makeMain() {
    splash?.close()
    splash = nil
    FileHandle.standardError.write(Data("Creating main window\n".utf8))
    let c = WKWebViewConfiguration()
    configure(c)
    web = view(c)
    mainWindow = NSWindow(
      contentRect: NSRect(x: 0, y: 0, width: 1400, height: 900),
      styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false
    )
    mainWindow.isReleasedWhenClosed = false
    mainWindow.title = "I-Simpa — Desktop Alpha"
    mainWindow.contentView = web
    mainWindow.delegate = self
    mainWindow.setFrameAutosaveName("WorkbenchMain")
    mainWindow.minSize = NSSize(width: 1000, height: 650)
    mainWindow.center()
    mainWindow.makeKeyAndOrderFront(nil)
    NSApp.activate(ignoringOtherApps: true)
    web.load(nativeRequest(URL(string: base.absoluteString + "/?native=1")!))
  }
  func api(_ action: String, _ args: [String: Any], _ done: @escaping (Any?, String?) -> Void) {
    var r = URLRequest(url: base.appendingPathComponent("api/v1/desktop/" + action))
    r.httpMethod = "POST"
    r.setValue("application/json", forHTTPHeaderField: "Content-Type")
    r.setValue(hostToken, forHTTPHeaderField: "X-Isimpa-Desktop-Token")
    r.httpBody = try? JSONSerialization.data(withJSONObject: args)
    r.timeoutInterval = 900
    URLSession.shared.dataTask(with: r) { data, response, error in
      let value = data.flatMap { try? JSONSerialization.jsonObject(with: $0) }
      let message =
        error?.localizedDescription
        ?? ((response as? HTTPURLResponse)?.statusCode == 200
          ? nil : ((value as? [String: Any])?["error"] as? String ?? "Native request failed"))
      DispatchQueue.main.async { done(value, message) }
    }.resume()
  }
  func reply(_ v: WKWebView, _ id: Any, _ value: Any? = nil, _ error: String? = nil) {
    v.evaluateJavaScript(
      "window.__isimpaReply(\(json(id)),\(error==nil ? "true":"false"),\(json(error ?? value ?? NSNull())))",
      completionHandler: nil)
  }
  func userContentController(_ controller: WKUserContentController, didReceive m: WKScriptMessage) {
    guard m.frameInfo.isMainFrame, let url = m.frameInfo.request.url, url.host == "127.0.0.1",
      url.port == base.port, let body = m.body as? [String: Any], let id = body["id"],
      let op = body["op"] as? String, let v = m.webView
    else { return }
    let args = body["args"] as? [String: Any] ?? [:]
    switch op {
    case "state":
      mainWindow.isDocumentEdited = args["dirty"] as? Bool ?? false
      mainWindow.title = args["title"] as? String ?? "I-Simpa"
      if projectTitle != mainWindow.title {
        projectTitle = mainWindow.title
        for window in windows {
          if let key = window.identifier?.rawValue, let title = panelTitles[key] {
            window.title = title + " — " + projectTitle
          }
        }
      }
      reply(v, id, [:])
    case "menus":
      guard v === web, args["version"] as? Int == 1,
        let definitions = args["menus"] as? [[String: Any]],
        definitions.count <= 8,
        definitions.allSatisfy({ d in
          guard let name = d["id"] as? String,
            ["File", "Edit", "Create", "View", "Tools", "Help"].contains(name),
            let label = d["label"] as? String, label.utf8.count < 256,
            let items = d["items"] as? [[String: Any]], items.count <= 150 else { return false }
          return items.allSatisfy { item in
            guard let id = item["id"] as? String, !id.isEmpty, id.utf8.count <= 256,
              let title = item["label"] as? String, title.utf8.count <= 4096,
              item["enabled"] is Bool else { return false }
            return true
          }
        }) else { reply(v, id, nil, "Invalid application menu definition"); return }
      applyMenus(definitions)
      reply(v, id, ["version": 1])
    case "editing-context":
      if v === (NSApp.keyWindow?.contentView as? WKWebView) { editingText = args["textEditing"] as? Bool ?? false }
      reply(v, id, [:])
    case "panel-window":
      guard v === web, let panel = args["id"] as? String,
        ["project", "properties", "worksheet", "viewport", "probe", "job", "room", "materials", "sources", "calculation", "calculation-project", "result-details", "run-history", "reflection-paths", "native-properties"].contains(panel),
        let title = args["title"] as? String, title.utf8.count <= 256 else {
        reply(v, id, nil, "Invalid panel window"); return
      }
      registerPanel(panel, title: title) { error in self.reply(v, id, [:], error) }
    case "panel-editing-context":
      if v === web, let panel = args["id"] as? String,
        NSApp.keyWindow?.identifier?.rawValue == "WorkbenchPanel-" + panel {
        editingText = args["textEditing"] as? Bool ?? false
      }
      reply(v, id, [:])
    case "ready":
      pageReady = true
      #if DESKTOP_QA
        if qaReadySeconds == nil { qaReadySeconds = Date().timeIntervalSince(qaStarted) }
      #endif
      reply(v, id, [:])
      if !launchFiles.isEmpty {
        let f = launchFiles.removeFirst()
        openTicket(URL(fileURLWithPath: f))
      }
    case "preferences":
      if let k = args["key"] as? String, k.hasPrefix("isimpa"),
        let value = args["value"] as? String, value.utf8.count < 1_048_576
      {
        var p = UserDefaults.standard.dictionary(forKey: "webPreferences") ?? [:]
        p[k] = value
        UserDefaults.standard.set(p, forKey: "webPreferences")
      }
      reply(v, id, [:])
    case "open":
      if let ticket = args["ticket"] as? String, let file = pendingFiles.removeValue(forKey: ticket)
      {
        openFile(file, v, id)
      } else {
        let p = NSOpenPanel()
        p.allowedFileTypes = ["isimpa", "proj"]
        p.allowsMultipleSelection = false
        p.begin { r in
          if r == .OK, let url = p.url {
            self.openFile(url, v, id)
          } else {
            self.reply(v, id, ["cancelled": true])
          }
        }
      }
    case "recent":
      api("recent", [:]) { data, error in
        guard error == nil, let paths = (data as? [String: Any])?["paths"] as? [String],
          !paths.isEmpty
        else {
          self.reply(v, id, ["cancelled": true])
          return
        }
        let a = NSAlert()
        a.messageText = "Recent projects"
        a.addButton(withTitle: "Open")
        a.addButton(withTitle: "Cancel")
        let list = NSPopUpButton(frame: NSRect(x: 0, y: 0, width: 520, height: 28))
        list.addItems(withTitles: paths)
        a.accessoryView = list
        if a.runModal() == .alertFirstButtonReturn {
          self.openFile(URL(fileURLWithPath: paths[list.indexOfSelectedItem]), v, id)
        } else {
          self.reply(v, id, ["cancelled": true])
        }
      }
    case "save":
      api("recent", ["context":args["context"] ?? [:]]) { data, error in
        let dest = (data as? [String: Any])?["destination"] as? String
        if args["force"] as? Bool != true, let dest = dest {
          self.saveFile(URL(fileURLWithPath: dest), args, v, id)
        } else {
          let p = NSSavePanel()
          self.savePanel = p
          p.allowedFileTypes = ["isimpa"]
          p.nameFieldStringValue = (args["name"] as? String ?? "Study") + ".isimpa"
          p.begin { r in
            self.savePanel = nil
            if let url = self.chosenSaveURL(r, p) {
              self.saveFile(url, args, v, id)
            } else {
              self.reply(v, id, ["cancelled": true])
            }
          }
        }
      }
    case "clipboard-text":
      if let text = args["text"] as? String, text.utf8.count < 16_777_216 {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(text, forType: .string)
        reply(v, id, [:])
      } else {
        reply(v, id, nil, "Clipboard content too large")
      }
    case "clipboard-png":
      if let b64 = args["base64"] as? String, let data = Data(base64Encoded: b64),
        data.count < 67_108_864, NSBitmapImageRep(data: data) != nil
      {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setData(data, forType: .png)
        reply(v, id, [:])
      } else {
        reply(v, id, nil, "Invalid clipboard image")
      }
    case "download":
      let p = NSSavePanel()
      self.savePanel = p
      p.nameFieldStringValue =
        URL(fileURLWithPath: args["name"] as? String ?? "Export").lastPathComponent
      p.begin { r in
        if r == .OK, let url = p.url {
          self.api("export", ["assetId": args["assetId"] ?? "", "path": url.path]) { value, error in
            self.reply(v, id, value, error)
          }
        } else {
          self.reply(v, id, ["cancelled": true])
        }
      }
    default: reply(v, id, nil, "Unsupported native action")
    }
  }
  func openFile(_ file: URL, _ v: WKWebView, _ id: Any) {
    api("open", ["path": file.path]) { value, error in
      if error == nil {
        NSDocumentController.shared.noteNewRecentDocumentURL(file)
        self.mainWindow.representedURL = file
      }
      self.reply(v, id, value, error)
    }
  }
  func chosenSaveURL(_ response: NSApplication.ModalResponse, _ panel: NSSavePanel) -> URL? {
    #if DESKTOP_QA
      if let url = qaSaveURL {
        qaSaveURL = nil
        return url
      }
    #endif
    return response == .OK ? panel.url : nil
  }
  func saveFile(_ file: URL, _ args: [String: Any], _ v: WKWebView, _ id: Any) {
    api("save", ["path": file.path, "context": args["context"] ?? [:]]) { value, error in
      if error == nil {
        NSDocumentController.shared.noteNewRecentDocumentURL(file)
        self.mainWindow.representedURL = file
      }
      self.reply(v, id, value, error)
    }
  }
  func openTicket(_ url: URL) {
    if !pageReady {
      launchFiles.append(url.path)
      return
    }
    let ticket = UUID().uuidString
    pendingFiles[ticket] = url
    web.evaluateJavaScript(
      "window.dispatchEvent(new CustomEvent('isimpa-desktop-action',{detail:{action:'open',ticket:\(json(ticket))}}))",
      completionHandler: nil)
  }
  func application(_ sender: NSApplication, openFiles filenames: [String]) {
    for file in filenames {
      if web == nil || !pageReady {
        launchFiles.append(file)
      } else {
        openTicket(URL(fileURLWithPath: file))
      }
    }
    sender.reply(toOpenOrPrint: .success)
  }
  func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool
  {
    mainWindow?.makeKeyAndOrderFront(nil)
    return true
  }
  func action(_ name: String) {
    let panel = NSApp.keyWindow?.identifier?.rawValue.replacingOccurrences(of: "WorkbenchPanel-", with: "")
    #if DESKTOP_QA
      qaLastAction = ["action":name,"panel":panel ?? "main"]
    #endif
    web?.evaluateJavaScript(
      "window.dispatchEvent(new CustomEvent('isimpa-desktop-action',{detail:{action:\(json(name)),panelId:\(json(panel ?? ""))}}))",
      completionHandler: nil)
  }
  @objc func openAction() { action("open") }
  @objc func saveAction() { action("save") }
  @objc func saveAsAction() { action("saveas") }
  @objc func newAction() { action("new") }
  @objc func recentAction() { action("recent") }
  @objc func resetPanels() {
    screensChanged()
    action("reset-panels")
  }
  @objc func screensChanged() {
    guard let safe = NSScreen.main?.visibleFrame else { return }
    for w in ([mainWindow].compactMap { $0 } + windows) {
      let titleBar = NSRect(x: w.frame.minX, y: w.frame.maxY - 30, width: w.frame.width, height: 30)
      if !NSScreen.screens.contains(where: {
        $0.visibleFrame.intersection(titleBar).width > 120
          && $0.visibleFrame.intersection(titleBar).height > 15
      }) {
        var f = w.frame
        f.size.width = min(f.width, safe.width)
        f.size.height = min(f.height, safe.height)
        f.origin = NSPoint(x: safe.minX + 10, y: safe.maxY - f.height - 10)
        w.setFrame(f, display: true)
      }
    }
  }
  func windowDidChangeBackingProperties(_ notification: Notification) {
    guard let window = notification.object as? NSWindow,
      let view = window.contentView as? WKWebView else { return }
    DispatchQueue.main.asyncAfter(deadline: .now()+0.1) {
      view.evaluateJavaScript("window.dispatchEvent(new Event('resize'))", completionHandler:nil)
    }
  }
  func registerPanel(_ panel: String, title: String, _ completion: @escaping (String?) -> Void) {
    let identifier = "WorkbenchPanel-" + panel
    panelTitles[identifier] = title
    if let existing = windows.first(where: { $0.identifier?.rawValue == identifier }) {
      existing.title = title + " — " + projectTitle; completion(nil); return
    }
    func find(_ index: Int) {
      guard index < windows.count else { completion("Panel window has closed"); return }
      let candidate = windows[index]
      guard let view = candidate.contentView as? WKWebView else { find(index + 1); return }
      view.evaluateJavaScript("window.name") { name, _ in
        if name as? String == "isimpa-panel-" + panel {
          candidate.identifier = NSUserInterfaceItemIdentifier(identifier)
          candidate.title = title + " — " + self.projectTitle
          _ = candidate.setFrameUsingName(identifier)
          candidate.setFrameAutosaveName(identifier)
          self.screensChanged(); completion(nil)
        } else { find(index + 1) }
      }
    }
    find(0)
  }
  @objc func undoAction() { editHistory(false) }
  @objc func redoAction() { editHistory(true) }
  func editHistory(_ redo: Bool) {
    guard let w = (NSApp.keyWindow?.contentView as? WKWebView) else {
      if redo { NSApp.keyWindow?.firstResponder?.undoManager?.redo() }
      else { NSApp.keyWindow?.firstResponder?.undoManager?.undo() }
      return
    }
    w.evaluateJavaScript(
      "!!document.activeElement?.closest('input,textarea,[contenteditable=true]')"
    ) { value, error in
      if value as? Bool == true {
        if redo { w.undoManager?.redo() } else { w.undoManager?.undo() }
      } else {
        self.action(redo ? "redo" : "undo")
      }
    }
  }
  @objc func inputChoice(_ item: NSMenuItem) {
    UserDefaults.standard.set(item.representedObject as? String, forKey: "navigationDevice")
    for i in item.menu!.items { i.state = i === item ? .on : .off }
  }
  @objc func commandAction(_ item: NSMenuItem) {
    guard let id = item.representedObject as? String else { return }
    if id == "undo" { undoAction(); return }
    if id == "redo" { redoAction(); return }
    if id == "reset-panels" { resetPanels(); return }
    action(id)
  }
  @objc func copyAction() {
    guard let view = NSApp.keyWindow?.contentView as? WKWebView else {
      NSApp.sendAction(#selector(NSText.copy(_:)), to: nil, from: self); return
    }
    view.evaluateJavaScript(
      "!!document.activeElement?.closest('input,textarea,[contenteditable=true]') || !!window.getSelection()?.toString()"
    ) { value, _ in
      if value as? Bool == true {
        NSApp.sendAction(#selector(NSText.copy(_:)), to: nil, from: self)
      } else {
        self.action("copy")
      }
    }
  }
  func validateMenuItem(_ item: NSMenuItem) -> Bool {
    if item.action == #selector(commandAction(_:)), let id = item.representedObject as? String {
      if (id == "undo" || id == "redo") && (editingText || NSApp.keyWindow?.firstResponder is NSTextView) { return true }
      return pageReady && commandEnabled[id] == true
    }
    if item.action == #selector(copyAction) { return pageReady }
    return true
  }
  func addInputMenu(_ parent: NSMenu) {
    let input = NSMenu(title: "Navigation device")
    let item = NSMenuItem(title: "Navigation device", action: nil, keyEquivalent: "")
    item.submenu = input
    parent.addItem(item)
    for (title, value) in [("Automatic", "automatic"), ("Trackpad / precise scrolling", "trackpad"), ("Mouse wheel", "mouse")] {
      let choice = input.addItem(withTitle: title, action: #selector(inputChoice(_:)), keyEquivalent: "")
      choice.target = self; choice.representedObject = value
      choice.state = (UserDefaults.standard.string(forKey: "navigationDevice") ?? "automatic") == value ? .on : .off
    }
  }
  func applyMenus(_ definitions: [[String: Any]]) {
    let signature = json(definitions)
    if menuDefinition == signature { return }
    menuDefinition = signature
    guard let main = NSApp.mainMenu else { return }
    for item in main.items where item.submenu?.title != "Window" && item !== main.items.first {
      main.removeItem(item)
    }
    commandEnabled = [:]
    var index = 1
    for definition in definitions {
      let id = definition["id"] as! String, title = definition["label"] as! String
      let submenu = NSMenu(title: title), rootItem = NSMenuItem(title: title, action: nil, keyEquivalent: "")
      rootItem.submenu = submenu
      for command in definition["items"] as! [[String: Any]] {
        let name = command["id"] as! String
        commandEnabled[name] = command["enabled"] as? Bool ?? false
        let key = ["new-project": "n", "open": "o", "save": "s", "save-as": "S", "undo": "z", "redo": "Z"][name] ?? ""
        let item = submenu.addItem(withTitle: command["label"] as! String, action: #selector(commandAction(_:)), keyEquivalent: key)
        item.target = self; item.representedObject = name
        item.isEnabled = commandEnabled[name] == true
        item.toolTip = command["reason"] as? String
        if command["checked"] as? Bool == true { item.state = .on }
        if name == "redo" || name == "save-as" { item.keyEquivalentModifierMask = [.command, .shift]; item.keyEquivalent = key.lowercased() }
      }
      if id == "Edit" {
        submenu.addItem(.separator())
        for (title, action, key) in [("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(copyAction), "c"), ("Paste", #selector(NSText.paste(_:)), "v"), ("Select All", #selector(NSText.selectAll(_:)), "a")] {
          let item = submenu.addItem(withTitle: title, action: action, keyEquivalent: key)
          if key == "c" { item.target = self }
        }
      }
      if id == "View" { submenu.addItem(.separator()); addInputMenu(submenu) }
      if id == "Help" { main.addItem(rootItem) }
      else { main.insertItem(rootItem, at: index); index += 1 }
      if id == "Help" { NSApp.helpMenu = submenu }
    }
  }
  func menu() {
    let main = NSMenu()
    NSApp.mainMenu = main
    let appItem = NSMenuItem()
    main.addItem(appItem)
    let app = NSMenu()
    appItem.submenu = app
    app.addItem(withTitle: "About I-Simpa Alpha", action: #selector(about), keyEquivalent: "")
      .target = self
    app.addItem(.separator())
    app.addItem(
      withTitle: "Hide I-Simpa", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
    app.addItem(
      withTitle: "Quit I-Simpa", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
    let file = NSMenu(title: "File")
    let fileItem = NSMenuItem(title: "File", action: nil, keyEquivalent: "")
    main.addItem(fileItem)
    fileItem.submenu = file
    for (title, selector, key, shift) in [
      ("New project", #selector(newAction), "n", false),
      ("Open…", #selector(openAction), "o", false),
      ("Open Recent…", #selector(recentAction), "", false),
      ("Save", #selector(saveAction), "s", false), ("Save As…", #selector(saveAsAction), "s", true),
    ] {
      let i = file.addItem(withTitle: title, action: selector, keyEquivalent: key)
      i.target = self
      if shift { i.keyEquivalentModifierMask = [.command, .shift] }
    }
    let edit = NSMenu(title: "Edit")
    let e = NSMenuItem(title: "Edit", action: nil, keyEquivalent: "")
    main.addItem(e)
    e.submenu = edit
    for (title, selector, key) in [
      ("Undo", #selector(undoAction), "z"), ("Redo", #selector(redoAction), "Z"),
      ("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(NSText.copy(_:)), "c"),
      ("Paste", #selector(NSText.paste(_:)), "v"),
      ("Select All", #selector(NSText.selectAll(_:)), "a"),
    ] {
      let i = edit.addItem(withTitle: title, action: selector, keyEquivalent: key)
      if title == "Undo" || title == "Redo" { i.target = self }
    }
    let viewMenu = NSMenu(title: "View")
    let vi = NSMenuItem(title: "View", action: nil, keyEquivalent: "")
    main.addItem(vi)
    vi.submenu = viewMenu
    viewMenu.addItem(
      withTitle: "Restore panel layout", action: #selector(resetPanels), keyEquivalent: ""
    ).target = self
    let input = NSMenu(title: "Navigation device")
    let ii = NSMenuItem(title: "Navigation device", action: nil, keyEquivalent: "")
    viewMenu.addItem(ii)
    ii.submenu = input
    for (title, value) in [
      ("Automatic", "automatic"), ("Trackpad / precise scrolling", "trackpad"),
      ("Mouse wheel", "mouse"),
    ] {
      let i = input.addItem(withTitle: title, action: #selector(inputChoice(_:)), keyEquivalent: "")
      i.target = self
      i.representedObject = value
      i.state =
        (UserDefaults.standard.string(forKey: "navigationDevice") ?? "automatic") == value
        ? .on : .off
    }
    let windowMenu = NSMenu(title: "Window")
    let wi = NSMenuItem(title: "Window", action: nil, keyEquivalent: "")
    main.addItem(wi)
    wi.submenu = windowMenu
    NSApp.windowsMenu = windowMenu
    windowMenu.addItem(
      withTitle: "Minimize", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
  }
  @objc func about() {
    _ = alert(
      "I-Simpa Desktop Alpha",
      "Intel macOS · React/Three.js · local Python · SPPS/TetGen/classical theory. Offline alpha; ad-hoc signed, not notarized. Physical-device and other-platform qualification remains separate.",
      ["OK"])
  }
  func windowShouldClose(_ sender: NSWindow) -> Bool {
    if sender !== mainWindow {
      if stopping { return true }
      if closingChildren.contains(ObjectIdentifier(sender)) { return true }
      (sender.contentView as? WKWebView)?.evaluateJavaScript(
        "window.dispatchEvent(new Event('beforeunload'));window.close()", completionHandler: nil)
      return false
    }
    if stopping { return true }
    requestClose()
    return false
  }
  func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
    if web == nil {
      stopping = true
      process?.terminate()
      return .terminateNow
    }
    if stopping { return .terminateNow }
    requestClose()
    return .terminateCancel
  }
  func requestClose() {
    if closing { return }
    closing = true
    web.evaluateJavaScript("window.__isimpaDesktopState?.() ?? {}") { value, error in
      let s = value as? [String: Any] ?? [:]
      if s["busy"] as? Bool == true || (s["drafts"] as? Int ?? 0) > 0 {
        _ = alert(
          "Finish the current edit", "Apply or discard pending field edits before closing.",
          ["Keep editing"])
        self.closing = false
        return
      }
      self.api("status", [:]) { value, error in
        if let error=error{_ = alert("Cannot check calculations",error,["Keep open"]);self.closing=false;return}
        var state=s;state["activeJobs"]=max(s["activeJobs"] as? Int ?? 0,(value as? [String:Any])?["activeJobs"] as? Int ?? 0)
        self.confirmCalculationsAndClose(state)
      }
    }
  }
  func confirmCalculationsAndClose(_ s:[String:Any]){
    if (s["activeJobs"] as? Int ?? 0)>0 {
      if alert("Calculation in progress","Keep the app open, or cancel all its calculations and close.",["Keep open","Cancel calculations and close"])==0{closing=false;return}
      api("cancel",[:]){_,error in
        if let error=error{_ = alert("Cancellation in progress",error,["Keep open"]);self.closing=false;return}
        self.confirmSaveAndClose(s)
      };return
    }
    confirmSaveAndClose(s)
  }
  func confirmSaveAndClose(_ s:[String:Any]){
      if s["dirty"] as? Bool == true {
        let choice = alert(
          "Save changes?",
          "Save this study before closing? Applied inputs are also retained in local recovery.",
          ["Save", "Don't Save", "Cancel"])
        if choice == 2 {
          self.closing = false
          return
        }
        if choice == 0 {
          self.web.callAsyncJavaScript(
            "return await window.__isimpaDesktopSaveForClose()", arguments: [:], in: nil, in: .page
          ) { r in
            switch r {
            case .success(let value):
              if value as? Bool == true { self.finishClose() } else { self.closing = false }
            case .failure(let e):
              _ = alert("Save failed", e.localizedDescription, ["Keep open"])
              self.closing = false
            }
          }
          return
        }
      }
      self.finishClose()
  }
  func finishClose() {
    api("shutdown", [:]) { _, error in
      if let error = error {
        _ = alert("Could not finish shutdown", error, ["Keep open"])
        self.closing = false
        return
      }
      self.stopping = true
      self.process?.terminate()
      for w in self.windows { w.close() }
      NSApp.terminate(nil)
    }
  }
  func applicationWillTerminate(_ n: Notification) {
    stopping = true
    process?.terminate()
  }
  func webView(_ v: WKWebView, didFinish navigation: WKNavigation!)
  { /* React sends ready after its first state snapshot. */  }
  func webViewWebContentProcessDidTerminate(_ v: WKWebView) {
    _ = alert(
      "The view needs to reload",
      "Applied project inputs remain in the local service. Uncommitted field edits may need re-entry.",
      ["Reload"])
    v.reload()
  }
  func webView(
    _ v: WKWebView, decidePolicyFor action: WKNavigationAction,
    decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
  ) {
    guard let u = action.request.url else {
      decisionHandler(.cancel)
      return
    }
    if u.host == base.host && u.port == base.port || u.absoluteString == "about:blank" {
      decisionHandler(action.shouldPerformDownload ? .download : .allow)
    } else if ["blob", "data"].contains(u.scheme ?? "") {
      decisionHandler(.download)
    } else {
      if action.navigationType == .linkActivated && ["https", "http"].contains(u.scheme ?? "") {
        NSWorkspace.shared.open(u)
      }
      decisionHandler(.cancel)
    }
  }
  func webView(
    _ v: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
    for action: WKNavigationAction, windowFeatures: WKWindowFeatures
  ) -> WKWebView? {
    if let url = action.request.url, ["https", "http"].contains(url.scheme ?? ""),
      url.host != base.host
    {
      NSWorkspace.shared.open(url)
      return nil
    }
    let child = view(configuration)
    let screen = mainWindow.screen ?? NSScreen.main
    let bounds = screen?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1400, height: 900)
    let width = min(max(320, windowFeatures.width?.doubleValue ?? 900), bounds.width)
    let height = min(max(240, windowFeatures.height?.doubleValue ?? 700), bounds.height - 30)
    let w = NSWindow(
      contentRect: NSRect(x: max(bounds.minX, mainWindow.frame.minX + 40), y: max(bounds.minY, mainWindow.frame.maxY - height - 60), width: width, height: height),
      styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false
    )
    w.isReleasedWhenClosed = false
    w.title = "I-Simpa panel"
    w.contentView = child
    w.minSize = NSSize(width: 320, height: 240)
    w.delegate = self
    windows.append(w)
    w.makeKeyAndOrderFront(nil)
    return child
  }
  func webViewDidClose(_ v: WKWebView) {
    if let i = windows.firstIndex(where: { $0.contentView === v }) {
      let w = windows.remove(at: i)
      closingChildren.insert(ObjectIdentifier(w))
      w.close()
    }
  }
  func webView(
    _ v: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void
  ) {
    let p = NSOpenPanel()
    p.allowsMultipleSelection = parameters.allowsMultipleSelection
    p.canChooseDirectories = parameters.allowsDirectories
    p.begin { completionHandler($0 == .OK ? p.urls : nil) }
  }
  func webView(
    _ v: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void
  ) {
    _ = alert("I-Simpa", message, ["OK"])
    completionHandler()
  }
  func webView(
    _ v: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
    initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void
  ) { completionHandler(alert("I-Simpa", message, ["OK", "Cancel"]) == 0) }
  func webView(_ v: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload)
  { download.delegate = self }
  func webView(
    _ v: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload
  ) { download.delegate = self }
  func download(
    _ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String,
    completionHandler: @escaping (URL?) -> Void
  ) {
    let p = NSSavePanel()
    p.nameFieldStringValue = suggestedFilename
    p.begin { completionHandler($0 == .OK ? p.url : nil) }
  }
}
let application = NSApplication.shared
let host = Host()
application.delegate = host
application.setActivationPolicy(.regular)
withExtendedLifetime(host) { application.run() }
