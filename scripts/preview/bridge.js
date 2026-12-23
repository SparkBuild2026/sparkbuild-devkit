/*
 * SparkBuild DevKit Local Preview Bridge
 *
 * Wraps the official SparkBuild browser runtime (Pocket.data IndexedDB + Pocket SDK)
 * with:
 *   - Live reload & CSS hot-swap over SSE
 *   - Device safe-area & top-right capsule CSS variable simulation
 *   - Real-device prompt modal whenever a mini-app invokes a native phone capability
 *     (no mock native APIs)
 *   - Console, runtime error, SDK call, and Pocket.data Inspector telemetry
 */
(function () {
  if (window.__sparkbuildPreviewBridgeInstalled) return;
  window.__sparkbuildPreviewBridgeInstalled = true;

  var ctx = window.__sparkbuildPreview || {};
  var STORAGE_CONFIG_KEY = '__sparkbuild_preview_config_v1__';

  function safeParse(raw, fallback) {
    try { return raw ? JSON.parse(raw) : fallback; } catch (_) { return fallback; }
  }

  var DEFAULT_CONFIG = {
    lang: 'auto',
    insets: {
      hosted: true,
      safeTop: 62,
      safeBottom: 34,
      safeLeft: 0,
      safeRight: 0,
      capsuleTop: 68,
      capsuleHeight: 32,
      capsuleWidth: 87,
      capsuleRight: 8,
      contentTop: 110,
      colorScheme: 'auto'
    }
  };

  var i18n = window.__sparkbuildPreviewI18n || null;
  function currentLang() {
    return i18n ? i18n.resolveLang(config && config.lang) : 'en';
  }
  function t(key, vars) {
    return i18n ? i18n.t(currentLang(), key, vars) : key;
  }
  function capLabel(key) {
    return i18n ? i18n.capabilityLabel(currentLang(), key) : (key || 'Native Capability');
  }

  function loadConfig() {
    var saved = safeParse(localStorage.getItem(STORAGE_CONFIG_KEY), null);
    var merged = Object.assign({}, DEFAULT_CONFIG, saved || {});
    merged.insets = Object.assign({}, DEFAULT_CONFIG.insets, (saved && saved.insets) || {});
    return merged;
  }

  var isFramed = (window.parent && window.parent !== window);
  var config = loadConfig();

  function postToParent(type, payload) {
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage(Object.assign({ __sparkbuild: true, type: type }, payload || {}), '*');
      }
    } catch (_) {}
  }

  function sendServerLog(level, source, message, stack) {
    var entry = {
      level: level,
      source: source || 'app',
      message: String(message == null ? '' : message),
      stack: stack ? String(stack) : '',
      timestamp: new Date().toISOString()
    };
    postToParent('console', { entry: entry });
    try {
      fetch('/__sparkbuild__/log', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(entry),
        keepalive: true
      }).catch(function () {});
    } catch (_) {}
  }

  function serializeForLog(value, depth) {
    if (depth == null) depth = 0;
    if (value === null || value === undefined) return value;
    if (typeof value === 'string') return value.length > 400 ? value.slice(0, 400) + '…' : value;
    if (typeof value === 'number' || typeof value === 'boolean') return value;
    if (value instanceof Error) return { name: value.name, code: value.code, message: value.message };
    if (depth >= 3) return Array.isArray(value) ? '[Array(' + value.length + ')]' : '[Object]';
    if (Array.isArray(value)) return value.slice(0, 20).map(function (v) { return serializeForLog(v, depth + 1); });
    if (typeof value === 'object') {
      var out = {};
      Object.keys(value).slice(0, 25).forEach(function (k) {
        if (k === 'base64' && typeof value[k] === 'string') {
          out[k] = '<base64:' + value[k].length + ' chars>';
        } else {
          out[k] = serializeForLog(value[k], depth + 1);
        }
      });
      return out;
    }
    return String(value);
  }

  function formatConsoleArgs(args) {
    return Array.prototype.slice.call(args).map(function (item) {
      if (typeof item === 'string') return item;
      if (item instanceof Error) return item.stack || (item.name + ': ' + item.message);
      try { return JSON.stringify(serializeForLog(item)); } catch (_) { return String(item); }
    }).join(' ');
  }

  // Capture console + uncaught errors immediately before any project code executes
  ['log', 'info', 'warn', 'error'].forEach(function (level) {
    var orig = console[level];
    if (typeof orig !== 'function') return;
    console[level] = function () {
      sendServerLog(level, 'console', formatConsoleArgs(arguments));
      return orig.apply(console, arguments);
    };
  });

  window.addEventListener('error', function (ev) {
    var msg = ev.message || (ev.error && ev.error.message) || 'Script error';
    var src = ev.filename ? (ev.filename.split('/').pop() + (ev.lineno ? ':' + ev.lineno : '')) : 'window';
    sendServerLog('error', src, msg, ev.error && ev.error.stack);
  });

  window.addEventListener('unhandledrejection', function (ev) {
    var reason = ev.reason;
    if (reason && reason.pocketCapabilityUnavailable) return;
    var msg = (reason && reason.message) ? reason.message : String(reason);
    sendServerLog('error', 'promise', 'Unhandled rejection: ' + msg, reason && reason.stack);
  });

  // ---------------------------------------------------------------------------
  // Prepare official browser runtime (Pocket.data IndexedDB + Pocket SDK)
  // ---------------------------------------------------------------------------

  var rawManifest = ctx.manifest || {
    format: 'pocket.app',
    formatVersion: 2,
    app: { name: 'Mini App', description: '' },
    runtime: { entry: 'index.html', sdkVersion: 2, allowsPageZoom: false },
    capabilities: { required: [], optional: [] }
  };
  var rawSchema = ctx.schema || null;
  var dbProjectId = (ctx.projectId || 'sparkbuild-preview') + '-preview';

  window.__pocketExport = {
    id: dbProjectId,
    resources: Object.assign({}, ctx.resources || {}),
    nativeCapabilities: []
  };

  window.__pocketDocument = {
    manifest: rawManifest,
    schema: rawSchema
  };

  // Boot Part 1: Official ProjectBrowserRuntime (IndexedDB + Schema Validation)
  window.__sparkbuildRuntime.initBrowserRuntime();

  var officialBrowserCall = window.__pocketBrowserCall;
  var officialEnv = window.__pocketEnvironment;

  // Allow the mini-app UI to render in desktop preview without a startup blocker;
  // native capabilities will prompt the user to test on a real device when invoked.
  var officialConfigure = officialEnv.configure;
  officialEnv.configure = function (manifestValue, dataSchema) {
    var quietManifest = Object.assign({}, manifestValue || {}, {
      capabilities: { required: [], optional: [] }
    });
    return officialConfigure.call(officialEnv, quietManifest, dataSchema).then(function (ok) {
      setTimeout(pushDataSnapshot, 60);
      return ok;
    });
  };

  // ---------------------------------------------------------------------------
  // Device Insets & Standalone Fallback Modal (only used when opened outside workbench)
  // ---------------------------------------------------------------------------

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  var standaloneOverlay = null;
  var standaloneModalHost = null;

  function showStandaloneNativeModal(info) {
    if (!document.body) return;
    if (!standaloneOverlay || !standaloneOverlay.isConnected) {
      standaloneOverlay = document.createElement('div');
      standaloneOverlay.id = 'sparkbuild-native-notice';
      standaloneOverlay.style.cssText = 'position:fixed;inset:0;z-index:2147483640;';
      var shadow = standaloneOverlay.attachShadow({ mode: 'open' });
      shadow.innerHTML = ''
        + '<style>'
        + ':host{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,sans-serif;}'
        + '*{box-sizing:border-box;}'
        + '.backdrop{position:fixed;inset:0;background:rgba(15,23,42,0.52);backdrop-filter:blur(4px);display:flex;align-items:center;justify-content:center;padding:18px;}'
        + '.card{width:min(100%,340px);background:#ffffff;color:#0f172a;border-radius:18px;padding:18px;box-shadow:0 24px 60px rgba(0,0,0,0.28);border:1px solid rgba(15,23,42,0.08);}'
        + '.eyebrow{font-size:10px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#08aa7f;margin-bottom:6px;}'
        + 'h3{margin:0 0 8px;font-size:16px;line-height:1.35;}'
        + '.chip{display:inline-flex;align-items:center;gap:6px;padding:4px 9px;border-radius:8px;background:#ecfdf5;color:#065f46;font-size:11.5px;font-weight:600;margin-bottom:10px;font-family:ui-monospace,SFMono-Regular,monospace;}'
        + 'p{margin:0 0 14px;font-size:13px;line-height:1.55;color:#475569;}'
        + '.row{display:flex;justify-content:flex-end;}'
        + 'button{font:inherit;font-size:13px;font-weight:600;padding:8px 14px;border-radius:10px;border:0;background:#08aa7f;color:#fff;cursor:pointer;}'
        + '</style>'
        + '<div id="mount"></div>';
      document.body.appendChild(standaloneOverlay);
      standaloneModalHost = shadow.getElementById('mount');
    }
    var label = capLabel(info.labelKey || info.capability);
    standaloneModalHost.innerHTML = ''
      + '<div class="backdrop"><div class="card">'
      + '<div class="eyebrow">' + escapeHtml(t('nativeModalEyebrow')) + '</div>'
      + '<h3>' + escapeHtml(t('nativeModalTitle', { label: label })) + '</h3>'
      + '<div class="chip">' + escapeHtml(label) + ' · Pocket.' + escapeHtml(info.method) + '</div>'
      + '<p>' + escapeHtml(t('nativeModalStandaloneDesc', { label: label, path: t('appScanPath') })) + '</p>'
      + '<div class="row"><button type="button" id="sbClose">' + escapeHtml(t('gotIt')) + '</button></div>'
      + '</div></div>';
    standaloneModalHost.querySelector('#sbClose').onclick = function () {
      standaloneModalHost.innerHTML = '';
    };
  }

  function applyDeviceInsets() {
    if (!isFramed) return;
    var ins = config.insets || DEFAULT_CONFIG.insets;
    var styleId = 'pocket-preview-insets';
    var style = document.getElementById(styleId);
    if (!style && document.head) {
      style = document.createElement('style');
      style.id = styleId;
      document.head.appendChild(style);
    }
    if (style) {
      var hosted = !!ins.hosted;
      var css = ':root{'
        + '--pocket-safe-top:' + (ins.safeTop || 0) + 'px;'
        + '--pocket-safe-bottom:' + (ins.safeBottom || 0) + 'px;'
        + '--pocket-safe-left:' + (ins.safeLeft || 0) + 'px;'
        + '--pocket-safe-right:' + (ins.safeRight || 0) + 'px;'
        + '--pocket-capsule-top:' + (hosted ? (ins.capsuleTop || 0) : 0) + 'px;'
        + '--pocket-capsule-height:' + (hosted ? (ins.capsuleHeight || 32) : 0) + 'px;'
        + '--pocket-capsule-width:' + (hosted ? (ins.capsuleWidth || 87) : 0) + 'px;'
        + '--pocket-capsule-right:' + (hosted ? (ins.capsuleRight || 8) : 0) + 'px;'
        + '--pocket-content-top:' + (ins.contentTop != null ? ins.contentTop : (hosted ? (ins.safeTop || 0) + 48 : 16)) + 'px;'
        + '--sb-safe-top:' + (ins.safeTop || 0) + 'px;'
        + '}';
      if (ins.colorScheme === 'dark' || ins.colorScheme === 'light') {
        css += ':root{color-scheme:' + ins.colorScheme + ';}';
      }
      style.textContent = css;
    }
  }

  // ---------------------------------------------------------------------------
  // Native Capability Detection -> Prompt User to Test on Real Device
  // ---------------------------------------------------------------------------

  var METHOD_TO_NATIVE = {
    'camera.takePhoto': { cap: 'camera', labelKey: 'camera' },
    'camera.recordVideo': { cap: 'camera', labelKey: 'cameraVideo' },
    'audio.record': { cap: 'microphone', labelKey: 'microphone' },
    'photos.pick': { cap: 'photos', labelKey: 'photos' },
    'photos.save': { cap: 'photos', labelKey: 'photos' },
    'files.pick': { cap: 'files', labelKey: 'files' },
    'files.export': { cap: 'files', labelKey: 'files' },
    'files.exportPDF': { cap: 'files', labelKey: 'exportPDF' },
    'scan.code': { cap: 'camera', labelKey: 'scanCode' },
    'scan.text': { cap: 'camera', labelKey: 'scanText' },
    'ocr.recognize': { cap: 'ocr', labelKey: 'ocr' },
    'vision.analyze': { cap: 'vision', labelKey: 'vision' },
    'vision.removeBackground': { cap: 'vision', labelKey: 'visionBg' },
    'vision.straightenDocument': { cap: 'vision', labelKey: 'visionStraighten' },
    'speech.transcribe': { cap: 'speech', labelKey: 'speech' },
    'translate': { cap: 'translate', labelKey: 'translate' },
    'ai.chat': { cap: 'ai', labelKey: 'ai' },
    'notify.schedule': { cap: 'notify', labelKey: 'notify' },
    'notify.cancel': { cap: 'notify', labelKey: 'notify' },
    'alarms.schedule': { cap: 'alarms', labelKey: 'alarms' },
    'alarms.timer': { cap: 'alarms', labelKey: 'alarms' },
    'alarms.list': { cap: 'alarms', labelKey: 'alarms' },
    'alarms.cancel': { cap: 'alarms', labelKey: 'alarms' },
    'alarms.pause': { cap: 'alarms', labelKey: 'alarms' },
    'alarms.resume': { cap: 'alarms', labelKey: 'alarms' },
    'calendar.add': { cap: 'calendar', labelKey: 'calendar' },
    'reminders.add': { cap: 'reminders', labelKey: 'reminders' },
    'reminders.list': { cap: 'reminders', labelKey: 'reminders' },
    'reminders.complete': { cap: 'reminders', labelKey: 'reminders' },
    'reminders.remove': { cap: 'reminders', labelKey: 'reminders' },
    'contacts.pick': { cap: 'contacts', labelKey: 'contacts' },
    'auth.authenticate': { cap: 'biometrics', labelKey: 'biometrics' },
    'widgets.get': { cap: 'widgets', labelKey: 'widgets' },
    'widgets.set': { cap: 'widgets', labelKey: 'widgets' },
    'widgets.clear': { cap: 'widgets', labelKey: 'widgets' },
    'activities.start': { cap: 'liveActivities', labelKey: 'liveActivities' },
    'activities.update': { cap: 'liveActivities', labelKey: 'liveActivities' },
    'activities.end': { cap: 'liveActivities', labelKey: 'liveActivities' },
    'media.save': { cap: 'media', labelKey: 'media' },
    'media.list': { cap: 'media', labelKey: 'media' },
    'media.read': { cap: 'media', labelKey: 'media' },
    'media.remove': { cap: 'media', labelKey: 'media' }
  };

  function makeNativeUnavailableError(method, label) {
    var msg = t('nativeErrorMsg', { label: label, method: method });
    var err = window.PocketError ? new window.PocketError('unavailable', msg) : new Error(msg);
    err.code = 'unavailable';
    err.pocketCapabilityUnavailable = true;
    err.requiresRealDevice = true;
    return err;
  }

  function describeNativeMethod(method) {
    if (METHOD_TO_NATIVE[method]) {
      var entry = METHOD_TO_NATIVE[method];
      return {
        method: method,
        capability: entry.cap,
        labelKey: entry.labelKey,
        label: capLabel(entry.labelKey)
      };
    }
    var prefix = String(method || 'native').split('.')[0];
    return {
      method: String(method || 'native'),
      capability: prefix,
      labelKey: 'native',
      label: capLabel('native')
    };
  }

  function isBrowserSupportedCall(method, args) {
    if (!method) return false;
    if (method.indexOf('data.') === 0) return true;
    if (method === 'open' || method === 'print' || method === 'screen.keepAwake') return true;
    if (method === 'share' && !(args && args.files && args.files.length)) return true;
    return false;
  }

  function rejectWithRealDevicePrompt(method) {
    var info = describeNativeMethod(method);
    if (isFramed) {
      postToParent('nativeRequired', info);
    } else {
      showStandaloneNativeModal(info);
    }
    return Promise.reject(makeNativeUnavailableError(info.method, info.label));
  }

  // Wrap window.__pocketBrowserCall:
  // - Pure web / IndexedDB APIs run directly via officialBrowserCall
  // - Passive capability probes report available so mini-app UI renders normally
  // - Haptics triggers a subtle visual pulse without blocking normal taps
  // - Any actual native phone capability call pops up the Real Device prompt (no mocks)
  var callSeq = 0;
  window.__pocketBrowserCall = function (method, args) {
    var callId = ++callSeq;
    var started = performance.now();
    var promise;

    if (isBrowserSupportedCall(method, args)) {
      promise = Promise.resolve(officialBrowserCall(method, args));
    } else if (method === 'capabilities') {
      promise = Promise.resolve({
        camera: true,
        microphone: true,
        photos: true,
        files: true,
        notify: true,
        calendar: true,
        haptics: true,
        reminders: true,
        scanCode: true,
        scanText: true,
        ocr: true,
        widgets: true,
        liveActivities: true,
        biometrics: true,
        contacts: true,
        health: false,
        healthTypes: [],
        widgetTemplates: ['metric', 'progress', 'checklist', 'timer'],
        media: true,
        data: true,
        share: true,
        open: true,
        print: true,
        keepAwake: true,
        ai: true,
        speech: true,
        translate: true,
        alarms: true,
        motion: false,
        vision: true
      });
    } else if (method === 'auth.available') {
      promise = Promise.resolve({ available: true, type: 'faceID', deviceOwnerAuthentication: true });
    } else if (method === 'haptics.play') {
      postToParent('haptic', { style: (args && args.style) || 'selection' });
      promise = Promise.resolve({ ok: true, style: (args && args.style) || 'selection' });
    } else {
      promise = rejectWithRealDevicePrompt(method);
    }

    return promise.then(function (result) {
      var durationMs = Math.round(performance.now() - started);
      postToParent('sdkCall', {
        call: {
          id: callId,
          method: method,
          args: serializeForLog(args),
          ok: true,
          result: serializeForLog(result),
          durationMs: durationMs,
          time: new Date().toLocaleTimeString()
        }
      });
      if (method && /^data\.(create|update|remove|batch)$/.test(method)) {
        setTimeout(pushDataSnapshot, 30);
      }
      return result;
    }, function (err) {
      var durationMs = Math.round(performance.now() - started);
      var errObj = {
        code: (err && err.code) || 'error',
        message: (err && err.message) || String(err),
        requiresRealDevice: !!(err && err.requiresRealDevice)
      };
      postToParent('sdkCall', {
        call: {
          id: callId,
          method: method,
          args: serializeForLog(args),
          ok: false,
          error: errObj,
          durationMs: durationMs,
          time: new Date().toLocaleTimeString()
        }
      });
      throw err;
    });
  };

  // ---------------------------------------------------------------------------
  // Pocket.data IndexedDB Inspector Bridge
  // ---------------------------------------------------------------------------

  function readDataSnapshot() {
    return new Promise(function (resolve) {
      if (!rawSchema) {
        resolve({ hasSchema: false, schema: null, entities: {}, generation: 0, dbName: 'pocket-project-' + dbProjectId });
        return;
      }
      try {
        var req = indexedDB.open('pocket-project-' + dbProjectId, 1);
        req.onupgradeneeded = function () {
          if (!req.result.objectStoreNames.contains('project')) req.result.createObjectStore('project');
        };
        req.onerror = function () {
          var raw = localStorage.getItem('pocket-project-' + dbProjectId);
          var state = safeParse(raw, { generation: 0, entities: {} });
          resolve({ hasSchema: true, schema: rawSchema, entities: state.entities || {}, generation: state.generation || 0, dbName: 'localStorage' });
        };
        req.onsuccess = function () {
          var db = req.result;
          try {
            var tx = db.transaction('project', 'readonly');
            var getReq = tx.objectStore('project').get('state');
            getReq.onsuccess = function () {
              var state = getReq.result || { generation: 0, entities: {} };
              db.close();
              resolve({ hasSchema: true, schema: rawSchema, entities: state.entities || {}, generation: state.generation || 0, dbName: 'pocket-project-' + dbProjectId });
            };
            getReq.onerror = function () {
              db.close();
              resolve({ hasSchema: true, schema: rawSchema, entities: {}, generation: 0, dbName: 'pocket-project-' + dbProjectId });
            };
          } catch (_) {
            db.close();
            resolve({ hasSchema: true, schema: rawSchema, entities: {}, generation: 0, dbName: 'pocket-project-' + dbProjectId });
          }
        };
      } catch (_) {
        resolve({ hasSchema: true, schema: rawSchema, entities: {}, generation: 0, dbName: 'unavailable' });
      }
    });
  }

  function pushDataSnapshot() {
    readDataSnapshot().then(function (snap) {
      postToParent('dataSnapshot', { snapshot: snap });
    });
  }

  function clearProjectData() {
    try { localStorage.removeItem('pocket-project-' + dbProjectId); } catch (_) {}
    try {
      var delReq = indexedDB.deleteDatabase('pocket-project-' + dbProjectId);
      delReq.onsuccess = delReq.onerror = delReq.onblocked = function () { location.reload(); };
    } catch (_) {
      location.reload();
    }
  }

  // ---------------------------------------------------------------------------
  // Listen for Workbench Commands + SSE Live Reload (standalone & framed)
  // ---------------------------------------------------------------------------

  window.addEventListener('message', function (ev) {
    var msg = ev.data;
    if (!msg || !msg.__sparkbuild) return;
    if (msg.type === 'setConfig') {
      config = Object.assign({}, config, msg.config || {});
      if (msg.config && msg.config.insets) {
        config.insets = Object.assign({}, config.insets, msg.config.insets);
      }
      try { localStorage.setItem(STORAGE_CONFIG_KEY, JSON.stringify(config)); } catch (_) {}
      applyDeviceInsets();
    } else if (msg.type === 'requestData') {
      pushDataSnapshot();
    } else if (msg.type === 'clearData') {
      clearProjectData();
    } else if (msg.type === 'hotCss') {
      hotSwapStylesheets();
    }
  });

  function hotSwapStylesheets() {
    var links = Array.prototype.slice.call(document.querySelectorAll('link[rel="stylesheet"]'));
    var stamp = Date.now();
    links.forEach(function (link) {
      var href = link.getAttribute('href');
      if (!href || /^(?:https?:)?\/\//i.test(href)) return;
      var clean = href.replace(/([?&])__sb_t=\d+/, '$1').replace(/[?&]$/, '');
      link.setAttribute('href', clean + (clean.indexOf('?') >= 0 ? '&' : '?') + '__sb_t=' + stamp);
    });
  }

  // Standalone browser / LAN mobile browser connects directly to SSE for hot reload
  if (!isFramed && typeof EventSource === 'function') {
    var currentRev = ctx.revision || '';
    var es = new EventSource('/__sparkbuild__/events');
    es.addEventListener('update', function (ev) {
      var payload = safeParse(ev.data, null);
      if (!payload || !payload.revision || payload.revision === currentRev) return;
      currentRev = payload.revision;
      if (payload.cssOnly) {
        hotSwapStylesheets();
      } else {
        location.reload();
      }
    });
  }

  // Boot Part 2 & 3: Official Pocket SDK + Official Document Loader
  window.__sparkbuildRuntime.initPocketSDK();
  window.__sparkbuildRuntime.initDocumentLoader();

  // Re-apply simulated device insets after official #pocket-layout mounts on DOMContentLoaded
  function finalizePreviewMount() {
    applyDeviceInsets();
    postToParent('frameReady', { revision: ctx.revision || '' });
    pushDataSnapshot();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', finalizePreviewMount, { once: true });
  } else {
    finalizePreviewMount();
  }
})();
