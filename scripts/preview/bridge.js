/*
 * SparkBuild DevKit Local Preview Bridge
 *
 * Wraps the official SparkBuild browser runtime (Pocket.data IndexedDB + Pocket SDK)
 * with:
 *   - Live reload & CSS hot-swap over SSE
 *   - Device safe-area & top-right capsule CSS variable simulation + guide overlays
 *   - Interactive Mock Bridge for all native Pocket.* capabilities (toggleable vs strict mode)
 *   - Live Activity / Notification banner simulation inside the frame
 *   - Console, runtime error, SDK call, and Pocket.data Inspector telemetry
 */
(function () {
  if (window.__sparkbuildPreviewBridgeInstalled) return;
  window.__sparkbuildPreviewBridgeInstalled = true;

  var ctx = window.__sparkbuildPreview || {};
  var STORAGE_CONFIG_KEY = '__sparkbuild_preview_config_v1__';
  var STORAGE_GRANTS_KEY = '__sparkbuild_preview_grants_v1__:' + (ctx.projectId || 'default');
  var STORAGE_MOCK_STATE_KEY = '__sparkbuild_preview_mock_state_v1__:' + (ctx.projectId || 'default');

  function safeParse(raw, fallback) {
    try { return raw ? JSON.parse(raw) : fallback; } catch (_) { return fallback; }
  }

  var DEFAULT_CONFIG = {
    strictBrowserMode: false,
    autoAllow: false,
    showGuides: false,
    insets: {
      hosted: true,
      safeTop: 59,
      safeBottom: 34,
      safeLeft: 0,
      safeRight: 0,
      capsuleTop: 65,
      capsuleHeight: 32,
      capsuleWidth: 87,
      capsuleRight: 8,
      contentTop: 107,
      colorScheme: 'auto'
    },
    capabilityStates: {}
  };

  function loadConfig() {
    var saved = safeParse(localStorage.getItem(STORAGE_CONFIG_KEY), null);
    var merged = Object.assign({}, DEFAULT_CONFIG, saved || {});
    merged.insets = Object.assign({}, DEFAULT_CONFIG.insets, (saved && saved.insets) || {});
    merged.capabilityStates = Object.assign({}, (saved && saved.capabilityStates) || {});
    return merged;
  }

  var isFramed = (window.parent && window.parent !== window);
  var config = loadConfig();
  var sessionGrants = safeParse(sessionStorage.getItem(STORAGE_GRANTS_KEY), {});
  var mockState = safeParse(sessionStorage.getItem(STORAGE_MOCK_STATE_KEY), {
    reminders: [],
    notifications: [],
    alarms: [],
    widget: { card: null, revision: 0, generation: 0 },
    activity: null
  });

  function saveMockState() {
    try { sessionStorage.setItem(STORAGE_MOCK_STATE_KEY, JSON.stringify(mockState)); } catch (_) {}
  }

  function saveGrants() {
    try { sessionStorage.setItem(STORAGE_GRANTS_KEY, JSON.stringify(sessionGrants)); } catch (_) {}
  }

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
    var msg = (reason && reason.message) ? reason.message : String(reason);
    sendServerLog('error', 'promise', 'Unhandled rejection: ' + msg, reason && reason.stack);
  });

  // ---------------------------------------------------------------------------
  // Prepare official runtime inputs & mediaRef adaptation in Mock Mode
  // ---------------------------------------------------------------------------

  var rawManifest = ctx.manifest || {
    format: 'pocket.app',
    formatVersion: 2,
    app: { name: 'Mini App', description: '' },
    runtime: { entry: 'index.html', sdkVersion: 2, allowsPageZoom: false },
    capabilities: { required: [], optional: [] }
  };
  var rawSchema = ctx.schema || null;
  var mediaRefFields = {}; // entity -> Set(fieldName)

  function buildEffectiveSchema(schemaObj, strictMode) {
    mediaRefFields = {};
    if (!schemaObj || !schemaObj.entities) return schemaObj;
    var cloned = JSON.parse(JSON.stringify(schemaObj));
    Object.keys(cloned.entities).forEach(function (entityName) {
      var fields = (cloned.entities[entityName] && cloned.entities[entityName].fields) || {};
      Object.keys(fields).forEach(function (fieldName) {
        if (fields[fieldName] && fields[fieldName].type === 'mediaRef') {
          if (!mediaRefFields[entityName]) mediaRefFields[entityName] = {};
          mediaRefFields[entityName][fieldName] = true;
          if (!strictMode) {
            // Allow storing media UUID strings in IndexedDB during Interactive Mock preview
            fields[fieldName] = {
              type: 'string',
              required: !!fields[fieldName].required,
              default: Object.prototype.hasOwnProperty.call(fields[fieldName], 'default') ? fields[fieldName].default : null
            };
          }
        }
      });
    });
    return cloned;
  }

  var effectiveSchema = buildEffectiveSchema(rawSchema, config.strictBrowserMode);
  var dbProjectId = (ctx.projectId || 'sparkbuild-preview') + (config.strictBrowserMode ? '-strict' : '-mock');

  window.__pocketExport = {
    id: dbProjectId,
    resources: Object.assign({}, ctx.resources || {}),
    nativeCapabilities: config.strictBrowserMode ? (ctx.nativeCapabilities || []) : []
  };

  window.__pocketDocument = {
    manifest: rawManifest,
    schema: effectiveSchema
  };

  // Boot Part 1: Official ProjectBrowserRuntime (IndexedDB + Schema Validation)
  window.__sparkbuildRuntime.initBrowserRuntime();

  var officialBrowserCall = window.__pocketBrowserCall;
  var officialEnv = window.__pocketEnvironment;

  // Patch configure so Interactive Mock Mode validates schema + opens DB
  // without popping up the standalone "Open in SparkBuild" blocker sheet.
  var officialConfigure = officialEnv.configure;
  officialEnv.configure = function (manifestValue, dataSchema) {
    if (!config.strictBrowserMode) {
      var quietManifest = Object.assign({}, manifestValue || {}, {
        capabilities: { required: [], optional: [] }
      });
      return officialConfigure.call(officialEnv, quietManifest, dataSchema).then(function (ok) {
        setTimeout(pushDataSnapshot, 60);
        return ok;
      });
    }
    return officialConfigure.call(officialEnv, manifestValue, dataSchema);
  };

  // ---------------------------------------------------------------------------
  // Shadow DOM Overlay UI (Consent prompts, Interactive Pickers, Guides, Banners)
  // ---------------------------------------------------------------------------

  var overlayHost = null;
  var overlayShadow = null;
  var guideEl = null;
  var toastContainer = null;
  var modalContainer = null;

  function ensureOverlay() {
    if (overlayHost && overlayHost.isConnected) return overlayShadow;
    if (!document.body) return null;
    overlayHost = document.createElement('div');
    overlayHost.id = 'sparkbuild-preview-overlay';
    overlayHost.style.cssText = 'position:fixed;inset:0;z-index:2147483640;pointer-events:none;';
    overlayShadow = overlayHost.attachShadow({ mode: 'open' });
    overlayShadow.innerHTML = ''
      + '<style>'
      + ':host{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Roboto,sans-serif;font-size:14px;color:#111827;}'
      + '*{box-sizing:border-box;}'
      + '.guides{position:fixed;inset:0;pointer-events:none;display:none;}'
      + '.guides.active{display:block;}'
      + '.g-box{position:fixed;border:1px dashed rgba(8,170,127,0.85);background:rgba(8,170,127,0.10);font:600 10px/1.2 ui-monospace,SFMono-Regular,monospace;color:#065f46;display:flex;align-items:center;justify-content:center;overflow:hidden;}'
      + '.g-capsule{border-color:rgba(239,68,68,0.9);background:rgba(239,68,68,0.16);color:#991b1b;border-radius:16px;}'
      + '.g-bottom{border-color:rgba(59,130,246,0.85);background:rgba(59,130,246,0.10);color:#1e40af;}'
      + '.toasts{position:fixed;top:calc(var(--sb-safe-top,59px) + 46px);left:12px;right:12px;display:flex;flex-direction:column;gap:8px;pointer-events:none;}'
      + '.toast{pointer-events:auto;background:rgba(24,24,27,0.94);color:#f9fafb;border-radius:16px;padding:10px 14px;box-shadow:0 10px 30px rgba(0,0,0,0.28);backdrop-filter:blur(12px);animation:sbIn .2s ease-out;}'
      + '.toast-title{font-weight:600;font-size:13px;display:flex;align-items:center;justify-content:space-between;gap:8px;}'
      + '.toast-badge{font-size:10px;text-transform:uppercase;letter-spacing:.06em;color:#34d399;}'
      + '.toast-body{font-size:12px;color:#d4d4d8;margin-top:3px;}'
      + '.modal-backdrop{position:fixed;inset:0;background:rgba(15,23,42,0.48);backdrop-filter:blur(4px);display:flex;align-items:center;justify-content:center;padding:18px;pointer-events:auto;animation:sbFade .15s ease-out;}'
      + '.modal{width:min(100%,336px);max-height:85vh;overflow:auto;background:#ffffff;color:#111827;border-radius:20px;box-shadow:0 24px 60px rgba(0,0,0,0.28);padding:18px;border:1px solid rgba(0,0,0,0.08);}'
      + '.modal-eyebrow{font-size:10px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#08aa7f;margin-bottom:6px;}'
      + '.modal h3{margin:0 0 6px;font-size:17px;line-height:1.3;}'
      + '.modal p{margin:0 0 12px;font-size:13px;line-height:1.5;color:#4b5563;}'
      + '.modal input[type="text"],.modal textarea{width:100%;font:inherit;font-size:14px;padding:9px 11px;border:1px solid #d1d5db;border-radius:10px;margin-bottom:10px;color:#111827;background:#f9fafb;}'
      + '.modal textarea{min-height:88px;resize:vertical;}'
      + '.sample-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px;}'
      + '.sample-btn{border:1px solid #e5e7eb;background:#f9fafb;border-radius:12px;padding:8px;cursor:pointer;text-align:left;transition:border-color .15s,background .15s;}'
      + '.sample-btn:hover{border-color:#08aa7f;background:#ecfdf5;}'
      + '.sample-thumb{width:100%;height:56px;border-radius:8px;object-fit:cover;display:block;margin-bottom:5px;background:#e5e7eb;}'
      + '.sample-label{font-size:12px;font-weight:600;color:#111827;}'
      + '.contact-list{display:flex;flex-direction:column;gap:6px;margin-bottom:12px;}'
      + '.contact-item{display:flex;align-items:center;gap:10px;padding:8px 10px;border:1px solid #e5e7eb;border-radius:12px;cursor:pointer;background:#f9fafb;}'
      + '.contact-item.selected{border-color:#08aa7f;background:#ecfdf5;}'
      + '.contact-name{font-weight:600;font-size:13px;}'
      + '.contact-sub{font-size:11px;color:#6b7280;}'
      + '.btn-row{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap;margin-top:8px;}'
      + 'button.sb-btn{font:inherit;font-size:13px;font-weight:600;padding:8px 14px;border-radius:10px;border:1px solid #d1d5db;background:#fff;color:#374151;cursor:pointer;}'
      + 'button.sb-btn:hover{background:#f3f4f6;}'
      + 'button.sb-btn.primary{background:#08aa7f;border-color:#08aa7f;color:#fff;}'
      + 'button.sb-btn.primary:hover{background:#06916c;}'
      + 'button.sb-btn.danger{background:#fef2f2;border-color:#fecaca;color:#b91c1c;}'
      + '.file-drop{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;padding:10px;border:1.5px dashed #9ca3af;border-radius:12px;background:#f9fafb;color:#374151;font-weight:600;font-size:13px;cursor:pointer;margin-bottom:10px;}'
      + '.file-drop:hover{border-color:#08aa7f;color:#065f46;background:#ecfdf5;}'
      + '@keyframes sbIn{from{opacity:0;transform:translateY(-8px);}to{opacity:1;transform:none;}}'
      + '@keyframes sbFade{from{opacity:0;}to{opacity:1;}}'
      + '</style>'
      + '<div class="guides" id="sb-guides"></div>'
      + '<div class="toasts" id="sb-toasts"></div>'
      + '<div id="sb-modal"></div>';
    document.body.appendChild(overlayHost);
    guideEl = overlayShadow.getElementById('sb-guides');
    toastContainer = overlayShadow.getElementById('sb-toasts');
    modalContainer = overlayShadow.getElementById('sb-modal');
    renderGuides();
    return overlayShadow;
  }

  function showToast(badge, title, body) {
    if (!ensureOverlay()) return;
    var el = document.createElement('div');
    el.className = 'toast';
    el.innerHTML = '<div class="toast-title"><span></span><span class="toast-badge"></span></div>'
      + (body ? '<div class="toast-body"></div>' : '');
    el.querySelector('.toast-title span:first-child').textContent = title;
    el.querySelector('.toast-badge').textContent = badge;
    if (body) el.querySelector('.toast-body').textContent = body;
    toastContainer.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.remove(); }, 3200);
  }

  function openModal(builder) {
    return new Promise(function (resolve, reject) {
      function mount() {
        ensureOverlay();
        modalContainer.innerHTML = '';
        var backdrop = document.createElement('div');
        backdrop.className = 'modal-backdrop';
        var box = document.createElement('div');
        box.className = 'modal';
        backdrop.appendChild(box);
        modalContainer.appendChild(backdrop);
        function finish(val) {
          modalContainer.innerHTML = '';
          resolve(val);
        }
        function fail(err) {
          modalContainer.innerHTML = '';
          reject(err);
        }
        builder(box, finish, fail);
      }
      if (document.body) mount();
      else document.addEventListener('DOMContentLoaded', mount, { once: true });
    });
  }

  // ---------------------------------------------------------------------------
  // Device Insets, Safe Area CSS & Guide Overlays
  // ---------------------------------------------------------------------------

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
    renderGuides();
  }

  function renderGuides() {
    if (!guideEl) return;
    var ins = config.insets || DEFAULT_CONFIG.insets;
    guideEl.classList.toggle('active', !!config.showGuides);
    if (!config.showGuides) {
      guideEl.innerHTML = '';
      return;
    }
    var parts = [];
    if (ins.safeTop > 0) {
      parts.push('<div class="g-box" style="top:0;left:0;right:0;height:' + ins.safeTop + 'px">safe-top ' + ins.safeTop + 'px</div>');
    }
    if (ins.contentTop > (ins.safeTop || 0)) {
      parts.push('<div class="g-box" style="top:' + (ins.safeTop || 0) + 'px;left:0;right:0;height:' + (ins.contentTop - (ins.safeTop || 0)) + 'px">content-top ' + ins.contentTop + 'px</div>');
    }
    if (ins.hosted && ins.capsuleHeight > 0) {
      parts.push('<div class="g-box g-capsule" style="top:' + ins.capsuleTop + 'px;right:' + ins.capsuleRight + 'px;width:' + ins.capsuleWidth + 'px;height:' + ins.capsuleHeight + 'px">capsule</div>');
    }
    if (ins.safeBottom > 0) {
      parts.push('<div class="g-box g-bottom" style="bottom:0;left:0;right:0;height:' + ins.safeBottom + 'px">safe-bottom ' + ins.safeBottom + 'px</div>');
    }
    guideEl.innerHTML = parts.join('');
  }

  // ---------------------------------------------------------------------------
  // Sample Asset Generators (100% Offline Canvas / Audio)
  // ---------------------------------------------------------------------------

  function makeSampleImageDataUrl(kind) {
    var canvas = document.createElement('canvas');
    canvas.width = 640;
    canvas.height = 480;
    var c = canvas.getContext('2d');
    if (kind === 'receipt') {
      c.fillStyle = '#faf8f2';
      c.fillRect(0, 0, 640, 480);
      c.fillStyle = '#1f2937';
      c.font = 'bold 28px ui-monospace,monospace';
      c.fillText('BLUE BOTTLE COFFEE', 130, 72);
      c.font = '18px ui-monospace,monospace';
      c.fillText('2026-12-23  09:42 AM', 130, 112);
      c.fillText('--------------------------------', 110, 148);
      c.fillText('Latte (Oat Milk)         $6.50', 110, 194);
      c.fillText('Almond Croissant         $5.25', 110, 234);
      c.fillText('Tax                      $1.03', 110, 274);
      c.fillText('--------------------------------', 110, 310);
      c.font = 'bold 24px ui-monospace,monospace';
      c.fillText('TOTAL                   $12.78', 110, 358);
      c.font = '15px ui-monospace,monospace';
      c.fillStyle = '#6b7280';
      c.fillText('SparkBuild Dev Preview Sample', 165, 424);
    } else if (kind === 'landscape') {
      var g = c.createLinearGradient(0, 0, 0, 480);
      g.addColorStop(0, '#0ea5e9');
      g.addColorStop(0.55, '#bae6fd');
      g.addColorStop(0.56, '#059669');
      g.addColorStop(1, '#064e3b');
      c.fillStyle = g;
      c.fillRect(0, 0, 640, 480);
      c.fillStyle = '#fef08a';
      c.beginPath(); c.arc(510, 105, 46, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#047857';
      c.beginPath(); c.moveTo(0, 320); c.lineTo(190, 175); c.lineTo(390, 320); c.fill();
      c.fillStyle = '#065f46';
      c.beginPath(); c.moveTo(220, 340); c.lineTo(440, 150); c.lineTo(640, 340); c.fill();
    } else if (kind === 'portrait') {
      var pg = c.createLinearGradient(0, 0, 640, 480);
      pg.addColorStop(0, '#d1fae5');
      pg.addColorStop(1, '#a7f3d0');
      c.fillStyle = pg;
      c.fillRect(0, 0, 640, 480);
      c.fillStyle = '#065f46';
      c.beginPath(); c.arc(320, 190, 76, 0, Math.PI * 2); c.fill();
      c.beginPath(); c.arc(320, 420, 145, Math.PI, 0); c.fill();
      c.fillStyle = '#ecfdf5';
      c.beginPath(); c.arc(294, 180, 9, 0, Math.PI * 2); c.arc(346, 180, 9, 0, Math.PI * 2); c.fill();
      c.strokeStyle = '#ecfdf5'; c.lineWidth = 6; c.lineCap = 'round';
      c.beginPath(); c.arc(320, 200, 26, 0.2 * Math.PI, 0.8 * Math.PI); c.stroke();
    } else {
      c.fillStyle = '#111827';
      c.fillRect(0, 0, 640, 480);
      c.fillStyle = '#ffffff';
      c.fillRect(190, 80, 260, 260);
      c.fillStyle = '#111827';
      for (var y = 0; y < 9; y++) {
        for (var x = 0; x < 9; x++) {
          if ((x * 7 + y * 13) % 3 !== 0 || (x < 3 && y < 3) || (x > 5 && y < 3) || (x < 3 && y > 5)) {
            c.fillRect(212 + x * 24, 102 + y * 24, 20, 20);
          }
        }
      }
      c.fillStyle = '#34d399';
      c.font = 'bold 20px ui-monospace,monospace';
      c.fillText('SKU-2026-SPARKBUILD', 202, 396);
    }
    return canvas.toDataURL('image/png');
  }

  function makeSilentWavBase64(durationSec) {
    var sampleRate = 8000;
    var numSamples = Math.max(800, Math.min(24000, Math.floor(sampleRate * (durationSec || 1))));
    var buffer = new ArrayBuffer(44 + numSamples * 2);
    var view = new DataView(buffer);
    function writeStr(off, str) { for (var i = 0; i < str.length; i++) view.setUint8(off + i, str.charCodeAt(i)); }
    writeStr(0, 'RIFF');
    view.setUint32(4, 36 + numSamples * 2, true);
    writeStr(8, 'WAVE');
    writeStr(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeStr(36, 'data');
    view.setUint32(40, numSamples * 2, true);
    // Gentle 440Hz chime fade-out so preview playback confirms audio works
    for (var i = 0; i < numSamples; i++) {
      var env = Math.max(0, 1 - i / numSamples);
      var sample = Math.sin((2 * Math.PI * 440 * i) / sampleRate) * 0.18 * env;
      view.setInt16(44 + i * 2, Math.floor(sample * 32767), true);
    }
    var bytes = new Uint8Array(buffer);
    var bin = '';
    for (var j = 0; j < bytes.length; j++) bin += String.fromCharCode(bytes[j]);
    return btoa(bin);
  }

  function uploadDevMedia(base64, mime, name, extra) {
    return fetch('/__sparkbuild__/media', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(Object.assign({ base64: base64, mime: mime || 'application/octet-stream', name: name || '' }, extra || {}))
    }).then(function (resp) {
      if (!resp.ok) throw makeError('unavailable', 'Preview media store failed.');
      return resp.json();
    });
  }

  function dataUrlToParts(dataUrl) {
    var idx = dataUrl.indexOf(',');
    var mime = idx > 5 ? dataUrl.slice(5, idx).split(';')[0] : 'application/octet-stream';
    return { mime: mime, base64: idx >= 0 ? dataUrl.slice(idx + 1) : dataUrl };
  }

  function fileToDataUrl(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(reader.result); };
      reader.onerror = function () { reject(makeError('invalid', 'Could not read selected file.')); };
      reader.readAsDataURL(file);
    });
  }

  function makeError(code, message) {
    if (window.PocketError) return new window.PocketError(code, message);
    var e = new Error(message || 'SparkBuild request failed.');
    e.code = code || 'unavailable';
    return e;
  }

  function makeUuid() {
    if (crypto && crypto.randomUUID) return crypto.randomUUID();
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (ch) {
      var r = (Math.random() * 16) | 0;
      return (ch === 'x' ? r : (r & 0x3) | 0x8).toString(16);
    });
  }

  // ---------------------------------------------------------------------------
  // Permission & Interactive Mock Engine
  // ---------------------------------------------------------------------------

  var METHOD_TO_CAP = {
    'camera.takePhoto': ['camera'],
    'camera.recordVideo': ['camera', 'microphone'],
    'audio.record': ['microphone'],
    'photos.pick': ['photos'],
    'photos.save': ['photos'],
    'files.pick': ['files'],
    'files.export': ['files'],
    'files.exportPDF': ['files'],
    'notify.schedule': ['notify'],
    'notify.cancel': ['notify'],
    'calendar.add': ['calendar'],
    'reminders.add': ['reminders'],
    'reminders.list': ['reminders'],
    'reminders.complete': ['reminders'],
    'reminders.remove': ['reminders'],
    'widgets.get': ['widgets'],
    'widgets.set': ['widgets'],
    'widgets.clear': ['widgets'],
    'activities.start': ['liveActivities'],
    'activities.update': ['liveActivities'],
    'activities.end': ['liveActivities'],
    'auth.authenticate': ['biometrics'],
    'contacts.pick': ['contacts'],
    'ai.chat': ['ai'],
    'alarms.schedule': ['alarms'],
    'alarms.timer': ['alarms'],
    'alarms.list': ['alarms'],
    'alarms.cancel': ['alarms'],
    'alarms.pause': ['alarms'],
    'alarms.resume': ['alarms'],
    'scan.code': ['camera'],
    'scan.text': ['camera']
  };

  var CAP_LABELS = {
    camera: 'Camera',
    microphone: 'Microphone',
    photos: 'Photos',
    files: 'Files',
    notify: 'Notifications',
    calendar: 'Calendar',
    reminders: 'Reminders',
    widgets: 'Home & Lock Screen Widgets',
    liveActivities: 'Live Activities',
    biometrics: 'Face ID / Touch ID',
    contacts: 'Contacts',
    ai: 'Host AI Service',
    speech: 'Speech Recognition',
    alarms: 'Alarms & Timers'
  };

  function getCapabilityMode(cap) {
    if (config.capabilityStates && config.capabilityStates[cap]) {
      return config.capabilityStates[cap];
    }
    return config.autoAllow ? 'allow' : 'prompt';
  }

  function isCapabilityAvailable(cap) {
    return getCapabilityMode(cap) !== 'unavailable';
  }

  async function ensurePermissions(method, args) {
    var caps = METHOD_TO_CAP[method] ? METHOD_TO_CAP[method].slice() : [];
    if (method === 'speech.transcribe') {
      caps = (args && args.media) ? ['speech'] : ['speech', 'microphone'];
    }
    for (var i = 0; i < caps.length; i++) {
      var cap = caps[i];
      var mode = getCapabilityMode(cap);
      if (mode === 'unavailable') {
        throw makeError('unavailable', (CAP_LABELS[cap] || cap) + ' is set to Unavailable in preview controls.');
      }
      if (mode === 'deny') {
        throw makeError('denied', (CAP_LABELS[cap] || cap) + ' permission denied in preview controls.');
      }
      if (mode === 'prompt' && !sessionGrants[cap]) {
        var allowed = await openModal(function (box, finish) {
          var appName = (rawManifest && rawManifest.app && rawManifest.app.name) || 'This Mini-App';
          box.innerHTML = ''
            + '<div class="modal-eyebrow">SparkBuild Permission Simulation</div>'
            + '<h3>Allow "' + escapeHtml(appName) + '" to use ' + escapeHtml(CAP_LABELS[cap] || cap) + '?</h3>'
            + '<p>Simulated native consent dialog for <code>' + escapeHtml(method) + '</code>. You can change per-capability rules anytime in the Inspector.</p>'
            + '<div class="btn-row">'
            + '<button class="sb-btn" data-act="deny">Don\'t Allow</button>'
            + '<button class="sb-btn primary" data-act="allow">Allow</button>'
            + '</div>';
          box.querySelector('[data-act="deny"]').onclick = function () { finish(false); };
          box.querySelector('[data-act="allow"]').onclick = function () { finish(true); };
        });
        if (!allowed) {
          throw makeError('denied', 'User declined ' + (CAP_LABELS[cap] || cap) + ' permission.');
        }
        sessionGrants[cap] = true;
        saveGrants();
      }
    }
  }

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  async function pickOrGenerateImages(title, subtitle, multiple, limit) {
    var samples = [
      { id: 'receipt', label: 'Sample Receipt', url: makeSampleImageDataUrl('receipt') },
      { id: 'landscape', label: 'Scenic Photo', url: makeSampleImageDataUrl('landscape') },
      { id: 'portrait', label: 'Portrait Face', url: makeSampleImageDataUrl('portrait') },
      { id: 'qr', label: 'QR / Product Tag', url: makeSampleImageDataUrl('qr') }
    ];
    var chosen = await openModal(function (box, finish, fail) {
      box.innerHTML = ''
        + '<div class="modal-eyebrow">Mock Capture / Picker</div>'
        + '<h3>' + escapeHtml(title) + '</h3>'
        + '<p>' + escapeHtml(subtitle) + '</p>'
        + '<label class="file-drop">Choose image from computer<input type="file" accept="image/*" ' + (multiple ? 'multiple ' : '') + 'style="display:none"></label>'
        + '<div class="sample-grid"></div>'
        + '<div class="btn-row"><button class="sb-btn" data-act="cancel">Cancel</button></div>';
      var grid = box.querySelector('.sample-grid');
      samples.forEach(function (s) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'sample-btn';
        btn.innerHTML = '<img class="sample-thumb" alt=""><div class="sample-label"></div>';
        btn.querySelector('img').src = s.url;
        btn.querySelector('.sample-label').textContent = s.label;
        btn.onclick = function () {
          var parts = dataUrlToParts(s.url);
          finish([{ base64: parts.base64, mime: parts.mime, name: s.id + '.png', width: 640, height: 480 }]);
        };
        grid.appendChild(btn);
      });
      var input = box.querySelector('input[type="file"]');
      input.onchange = async function () {
        var list = Array.prototype.slice.call(input.files || []).slice(0, limit || 1);
        if (!list.length) return;
        try {
          var results = [];
          for (var i = 0; i < list.length; i++) {
            var durl = await fileToDataUrl(list[i]);
            var parts = dataUrlToParts(durl);
            results.push({ base64: parts.base64, mime: parts.mime || list[i].type, name: list[i].name, width: 640, height: 480 });
          }
          finish(results);
        } catch (err) {
          fail(err);
        }
      };
      box.querySelector('[data-act="cancel"]').onclick = function () {
        fail(makeError('cancelled', 'Cancelled by user.'));
      };
    });
    var uploaded = [];
    for (var i = 0; i < chosen.length; i++) {
      var item = await uploadDevMedia(chosen[i].base64, chosen[i].mime, chosen[i].name, {
        width: chosen[i].width,
        height: chosen[i].height
      });
      uploaded.push(item);
    }
    return uploaded;
  }

  function buildJsonFromSchema(schema) {
    if (!schema || typeof schema !== 'object') return { summary: 'Mock AI JSON response', confidence: 0.95 };
    if (Array.isArray(schema.enum) && schema.enum.length) return schema.enum[0];
    if (schema.type === 'object' || schema.properties) {
      var obj = {};
      var props = schema.properties || {};
      Object.keys(props).forEach(function (k) {
        obj[k] = buildJsonFromSchema(props[k]);
      });
      return obj;
    }
    if (schema.type === 'array') return [buildJsonFromSchema(schema.items || { type: 'string' })];
    if (schema.type === 'number' || schema.type === 'integer') return 42;
    if (schema.type === 'boolean') return true;
    return 'Sample value';
  }

  async function mockNativeCall(method, args) {
    args = args || {};
    await ensurePermissions(method, args);

    // Media store
    if (method === 'media.save') {
      return uploadDevMedia(args.base64 || '', args.mime || 'application/octet-stream', args.name || 'media.bin');
    }
    if (method === 'media.list') {
      var rList = await fetch('/__sparkbuild__/media');
      return rList.json();
    }
    if (method === 'media.read') {
      var rGet = await fetch('/__sparkbuild__/media/' + encodeURIComponent(args.id || '') + '?meta=1');
      if (!rGet.ok) throw makeError('invalid', 'Media item not found.');
      return rGet.json();
    }
    if (method === 'media.remove') {
      await fetch('/__sparkbuild__/media/' + encodeURIComponent(args.id || ''), { method: 'DELETE' });
      return { removed: true };
    }

    // Haptics
    if (method === 'haptics.play') {
      postToParent('haptic', { style: args.style || 'selection' });
      return { ok: true, style: args.style || 'selection' };
    }

    // Camera & Photos
    if (method === 'camera.takePhoto') {
      var imgs = await pickOrGenerateImages(
        'Take Photo (' + (args.facing || 'back') + ')',
        'Pick a local image or use an offline sample photo.',
        false,
        1
      );
      return imgs[0];
    }
    if (method === 'photos.pick') {
      var lim = Math.max(1, Math.min(5, Number(args.limit || 1)));
      var picked = await pickOrGenerateImages(
        'Choose Photo' + (lim > 1 ? 's (up to ' + lim + ')' : ''),
        'Select image(s) from your computer or pick a sample.',
        lim > 1,
        lim
      );
      return { images: picked };
    }
    if (method === 'photos.save') {
      showToast('Photos', 'Saved to Photos (Mock)', 'Image exported to simulated system Photos library.');
      return { saved: true };
    }
    if (method === 'camera.recordVideo') {
      var vItem = await uploadDevMedia(makeSilentWavBase64(1.5), 'video/mp4', 'sample-video.mp4', { duration: 2.0 });
      showToast('Camera', 'Recorded Video (Mock)', 'Created simulated 2.0s video clip.');
      return vItem;
    }
    if (method === 'audio.record') {
      var dur = await openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Audio Recorder</div>'
          + '<h3>Recording Audio…</h3>'
          + '<p>Simulated microphone recording (max ' + escapeHtml(args.maxDuration || 30) + 's). Click Stop to produce a playable sample WAV clip.</p>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn primary" data-act="stop">Stop & Save Clip</button>'
          + '</div>';
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Recording cancelled.')); };
        box.querySelector('[data-act="stop"]').onclick = function () { finish(1.5); };
      });
      return uploadDevMedia(makeSilentWavBase64(dur), 'audio/wav', 'recording.wav', { duration: dur });
    }

    // Files
    if (method === 'files.pick') {
      var pickedFile = await openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock File Picker</div>'
          + '<h3>Choose a File</h3>'
          + '<p>Pick any file from your computer to pass into <code>Pocket.files.pick()</code>.</p>'
          + '<label class="file-drop">Browse local files…<input type="file" style="display:none"></label>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="sample">Use Sample notes.txt</button>'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '</div>';
        var input = box.querySelector('input[type="file"]');
        input.onchange = async function () {
          var f = input.files && input.files[0];
          if (!f) return;
          try {
            var durl = await fileToDataUrl(f);
            var parts = dataUrlToParts(durl);
            var textContent = (f.type.indexOf('text/') === 0 || /\.(txt|md|csv|json)$/i.test(f.name)) ? await f.text() : undefined;
            finish({ base64: parts.base64, mime: parts.mime || f.type || 'application/octet-stream', name: f.name, text: textContent });
          } catch (err) { fail(err); }
        };
        box.querySelector('[data-act="sample"]').onclick = function () {
          var txt = 'SparkBuild sample note\nCreated in local preview.';
          finish({ base64: btoa(unescape(encodeURIComponent(txt))), mime: 'text/plain', name: 'notes.txt', text: txt });
        };
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Cancelled by user.')); };
      });
      var savedFile = await uploadDevMedia(pickedFile.base64, pickedFile.mime, pickedFile.name);
      if (pickedFile.text !== undefined) savedFile.text = pickedFile.text;
      return savedFile;
    }
    if (method === 'files.export') {
      var blob = args.base64
        ? (function () {
            var bin = atob(args.base64), bytes = new Uint8Array(bin.length);
            for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
            return new Blob([bytes], { type: args.mime || 'application/octet-stream' });
          })()
        : new Blob([args.text || ''], { type: args.mime || 'text/plain;charset=utf-8' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = args.name || 'export.txt';
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 3000);
      showToast('Files', 'Exported ' + (args.name || 'file'), 'Downloaded via browser.');
      return { exported: true };
    }
    if (method === 'files.exportPDF') {
      showToast('PDF Export', 'Export PDF (Mock)', 'Triggered print/PDF preview for ' + (args.name || 'document.pdf'));
      return { exported: true, name: args.name || 'document.pdf' };
    }

    // Scan & OCR
    if (method === 'scan.code') {
      var codeResult = await openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Barcode / QR Scanner</div>'
          + '<h3>Simulate Code Scan</h3>'
          + '<p>Enter the value you want <code>Pocket.scan.code()</code> to return.</p>'
          + '<input type="text" value="https://sparkbuild.app/demo/42">'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn primary" data-act="ok">Return Code</button>'
          + '</div>';
        var inp = box.querySelector('input');
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Scan cancelled.')); };
        box.querySelector('[data-act="ok"]').onclick = function () { finish({ value: inp.value, type: 'qr' }); };
      });
      return codeResult;
    }
    if (method === 'scan.text') {
      var scanText = await openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Document Scanner</div>'
          + '<h3>Simulate Document OCR</h3>'
          + '<textarea>BLUE BOTTLE COFFEE\n2026-12-23 09:42\nLatte $6.50\nCroissant $5.25\nTOTAL $12.78</textarea>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn primary" data-act="ok">Return Text</button>'
          + '</div>';
        var ta = box.querySelector('textarea');
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Document scan cancelled.')); };
        box.querySelector('[data-act="ok"]').onclick = function () {
          var t = ta.value;
          var lines = t.split(/\r?\n/).filter(Boolean);
          finish({ text: t, pages: [{ text: t, lines: lines }] });
        };
      });
      return scanText;
    }
    if (method === 'ocr.recognize') {
      var lines = ['BLUE BOTTLE COFFEE', '2026-12-23 09:42 AM', 'Latte (Oat Milk) $6.50', 'Almond Croissant $5.25', 'TOTAL $12.78'];
      return { text: lines.join('\n'), lines: lines };
    }

    // Vision
    if (method === 'vision.analyze') {
      var feats = Array.isArray(args.features) ? args.features : ['faces', 'labels', 'barcodes'];
      var out = { width: 640, height: 480 };
      if (feats.indexOf('faces') >= 0) out.faces = [{ x: 0.35, y: 0.22, width: 0.3, height: 0.36, confidence: 0.96 }];
      if (feats.indexOf('labels') >= 0) out.labels = [{ label: 'coffee', confidence: 0.94 }, { label: 'receipt', confidence: 0.89 }];
      if (feats.indexOf('barcodes') >= 0) out.barcodes = [{ value: 'SKU-2026-SPARKBUILD', type: 'qr' }];
      return out;
    }
    if (method === 'vision.removeBackground' || method === 'vision.straightenDocument') {
      var durl = makeSampleImageDataUrl(method === 'vision.removeBackground' ? 'portrait' : 'receipt');
      var parts = dataUrlToParts(durl);
      return uploadDevMedia(parts.base64, parts.mime, method + '.png', { width: 640, height: 480 });
    }

    // Speech & Translate
    if (method === 'speech.transcribe') {
      if (args.media) {
        return { text: 'This is a simulated transcription of the saved recording.', language: args.language || 'en-US', duration: 2.1, onDevice: true };
      }
      return openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Speech Dictation</div>'
          + '<h3>Simulate Voice Input</h3>'
          + '<p>Type text to simulate live speech recognition (' + escapeHtml(args.language || navigator.language || 'en-US') + ').</p>'
          + '<textarea>Buy milk and coffee beans tomorrow morning</textarea>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn primary" data-act="done">Done</button>'
          + '</div>';
        var ta = box.querySelector('textarea');
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Dictation cancelled.')); };
        box.querySelector('[data-act="done"]').onclick = function () {
          finish({ text: ta.value.trim(), language: args.language || navigator.language || 'en-US', duration: 2.4, onDevice: true });
        };
      });
    }
    if (method === 'translate') {
      var target = args.to || 'en';
      var source = args.from || 'auto';
      if (Array.isArray(args.texts)) {
        var list = args.texts.map(function (s) { return '[' + target + '] ' + s; });
        return { translations: list, source: source, target: target };
      }
      var translated = '[' + target + '] ' + (args.text || '');
      return { text: translated, translations: [translated], source: source, target: target };
    }

    // AI
    if (method === 'ai.chat') {
      var promptText = args.prompt || (Array.isArray(args.messages) && args.messages.length ? args.messages[args.messages.length - 1].content : '');
      if (args.format === 'json') {
        var jsonVal = buildJsonFromSchema(args.schema);
        return { text: JSON.stringify(jsonVal, null, 2), json: jsonVal, usage: { inputTokens: 48, outputTokens: 32 } };
      }
      return {
        text: '[Mock SparkBuild AI] Received prompt (' + String(promptText).slice(0, 80) + '). Real responses run through the host AI provider on iOS/Android.',
        usage: { inputTokens: 48, outputTokens: 28 }
      };
    }

    // Notifications
    if (method === 'notify.schedule') {
      var nItem = {
        id: makeUuid(),
        title: args.title || 'Reminder',
        body: args.body || '',
        after: args.after || 60,
        scheduledAt: new Date().toISOString()
      };
      mockState.notifications.push(nItem);
      saveMockState();
      showToast('Notification Scheduled', nItem.title, (nItem.body || 'Fires in ' + nItem.after + 's'));
      return nItem;
    }
    if (method === 'notify.cancel') {
      mockState.notifications = mockState.notifications.filter(function (n) { return n.id !== args.id; });
      saveMockState();
      return { cancelled: true };
    }

    // Alarms
    if (method === 'alarms.schedule' || method === 'alarms.timer') {
      var isTimer = method === 'alarms.timer';
      var alarm = {
        id: makeUuid(),
        title: args.title || (isTimer ? 'Timer' : 'Alarm'),
        kind: isTimer ? 'timer' : 'alarm',
        state: isTimer ? 'countdown' : 'scheduled',
        seconds: args.seconds,
        at: args.at,
        time: args.time,
        repeats: args.repeats
      };
      mockState.alarms.push(alarm);
      saveMockState();
      showToast(isTimer ? 'Timer Started' : 'Alarm Scheduled', alarm.title, isTimer ? (alarm.seconds + 's countdown') : (alarm.time || alarm.at || 'Scheduled'));
      return alarm;
    }
    if (method === 'alarms.list') return { items: mockState.alarms.slice() };
    if (method === 'alarms.cancel') {
      mockState.alarms = mockState.alarms.filter(function (a) { return a.id !== args.id; });
      saveMockState();
      return { cancelled: true };
    }
    if (method === 'alarms.pause' || method === 'alarms.resume') {
      var found = mockState.alarms.find(function (a) { return a.id === args.id; });
      if (found) {
        found.state = method === 'alarms.pause' ? 'paused' : 'countdown';
        saveMockState();
      }
      return found || { id: args.id, state: method === 'alarms.pause' ? 'paused' : 'countdown' };
    }

    // Calendar
    if (method === 'calendar.add') {
      return openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Calendar Editor</div>'
          + '<h3>' + escapeHtml(args.title || 'New Event') + '</h3>'
          + '<p>Start: ' + escapeHtml(args.start || 'Now') + (args.end ? '<br>End: ' + escapeHtml(args.end) : '') + (args.notes ? '<br>' + escapeHtml(args.notes) : '') + '</p>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn primary" data-act="save">Add to Calendar</button>'
          + '</div>';
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Calendar event cancelled.')); };
        box.querySelector('[data-act="save"]').onclick = function () { finish({ saved: true }); };
      });
    }

    // Reminders
    if (method === 'reminders.add') {
      var rem = { id: makeUuid(), title: args.title || 'Untitled', completed: false, notes: args.notes || undefined, due: args.due || undefined };
      mockState.reminders.push(rem);
      saveMockState();
      return rem;
    }
    if (method === 'reminders.list') return { items: mockState.reminders.slice() };
    if (method === 'reminders.complete') {
      var targetRem = mockState.reminders.find(function (r) { return r.id === args.id; });
      if (!targetRem) throw makeError('invalid', 'Reminder not found.');
      targetRem.completed = args.completed !== false;
      saveMockState();
      return targetRem;
    }
    if (method === 'reminders.remove') {
      mockState.reminders = mockState.reminders.filter(function (r) { return r.id !== args.id; });
      saveMockState();
      return { removed: true };
    }

    // Contacts
    if (method === 'contacts.pick') {
      var sampleContacts = [
        { name: 'Alex Chen', phones: [{ label: 'mobile', value: '+1 415-555-0142' }], emails: [{ label: 'work', value: 'alex@example.com' }] },
        { name: 'Maya Lin', phones: [{ label: 'mobile', value: '+86 138-0013-8000' }], emails: [{ label: 'home', value: 'maya@example.com' }] },
        { name: 'Sam Rivera', phones: [{ label: 'mobile', value: '+1 650-555-0199' }], emails: [{ label: 'work', value: 'sam@example.com' }] }
      ];
      return openModal(function (box, finish, fail) {
        var selected = { 0: true };
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Contact Picker</div>'
          + '<h3>Select Contact' + (args.multiple ? 's' : '') + '</h3>'
          + '<div class="contact-list"></div>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn primary" data-act="ok">Confirm</button>'
          + '</div>';
        var listEl = box.querySelector('.contact-list');
        function renderList() {
          listEl.innerHTML = '';
          sampleContacts.forEach(function (c, idx) {
            var row = document.createElement('div');
            row.className = 'contact-item' + (selected[idx] ? ' selected' : '');
            row.innerHTML = '<div><div class="contact-name"></div><div class="contact-sub"></div></div>';
            row.querySelector('.contact-name').textContent = c.name;
            row.querySelector('.contact-sub').textContent = c.phones[0].value + ' · ' + c.emails[0].value;
            row.onclick = function () {
              if (!args.multiple) {
                selected = {};
                selected[idx] = true;
              } else {
                selected[idx] = !selected[idx];
              }
              renderList();
            };
            listEl.appendChild(row);
          });
        }
        renderList();
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Contact pick cancelled.')); };
        box.querySelector('[data-act="ok"]').onclick = function () {
          var chosen = sampleContacts.filter(function (_, idx) { return !!selected[idx]; });
          if (!chosen.length) { fail(makeError('cancelled', 'No contact selected.')); return; }
          finish({ contacts: chosen });
        };
      });
    }

    // Auth / Biometrics
    if (method === 'auth.available') {
      var avail = isCapabilityAvailable('biometrics');
      return { available: avail, type: avail ? 'faceID' : 'none', deviceOwnerAuthentication: avail };
    }
    if (method === 'auth.authenticate') {
      return openModal(function (box, finish, fail) {
        box.innerHTML = ''
          + '<div class="modal-eyebrow">Mock Face ID</div>'
          + '<h3>Authenticate</h3>'
          + '<p>' + escapeHtml(args.reason || 'Verify your identity to continue.') + '</p>'
          + '<div class="btn-row">'
          + '<button class="sb-btn" data-act="cancel">Cancel</button>'
          + '<button class="sb-btn danger" data-act="deny">Fail</button>'
          + '<button class="sb-btn primary" data-act="ok">Verify (Face ID)</button>'
          + '</div>';
        box.querySelector('[data-act="cancel"]').onclick = function () { fail(makeError('cancelled', 'Authentication cancelled.')); };
        box.querySelector('[data-act="deny"]').onclick = function () { fail(makeError('denied', 'Biometric authentication failed.')); };
        box.querySelector('[data-act="ok"]').onclick = function () { finish({ verified: true, policy: 'biometrics' }); };
      });
    }

    // Widgets
    if (method === 'widgets.get') {
      return Object.assign({}, mockState.widget);
    }
    if (method === 'widgets.set') {
      if (args.expectedRevision != null && args.expectedRevision !== mockState.widget.revision) {
        throw makeError('conflict', 'Widget revision conflict.');
      }
      mockState.widget = {
        card: args.card || null,
        revision: (mockState.widget.revision || 0) + 1,
        generation: (mockState.widget.generation || 0) + 1
      };
      saveMockState();
      postToParent('widget', { widget: mockState.widget });
      return Object.assign({}, mockState.widget);
    }
    if (method === 'widgets.clear') {
      mockState.widget = { card: null, revision: (mockState.widget.revision || 0) + 1, generation: (mockState.widget.generation || 0) + 1 };
      saveMockState();
      postToParent('widget', { widget: mockState.widget });
      return { cleared: true };
    }

    // Live Activities
    if (method === 'activities.start' || method === 'activities.update') {
      mockState.activity = args.card || null;
      saveMockState();
      postToParent('activity', { activity: mockState.activity });
      return { active: true, card: mockState.activity };
    }
    if (method === 'activities.end') {
      mockState.activity = null;
      saveMockState();
      postToParent('activity', { activity: null });
      return { active: false };
    }

    // Fallback to official browser implementations (share, open, print, screen.keepAwake)
    return officialBrowserCall(method, args);
  }

  // Wrap window.__pocketBrowserCall with logging + mock dispatch
  var callSeq = 0;
  window.__pocketBrowserCall = function (method, args) {
    var callId = ++callSeq;
    var started = performance.now();
    var promise;

    if (method && method.indexOf('data.') === 0) {
      promise = Promise.resolve(officialBrowserCall(method, args));
    } else if (config.strictBrowserMode) {
      promise = Promise.resolve(officialBrowserCall(method, args));
    } else if (method === 'capabilities') {
      promise = Promise.resolve({
        camera: isCapabilityAvailable('camera'),
        microphone: isCapabilityAvailable('microphone'),
        photos: isCapabilityAvailable('photos'),
        files: isCapabilityAvailable('files'),
        notify: isCapabilityAvailable('notify'),
        calendar: isCapabilityAvailable('calendar'),
        haptics: true,
        reminders: isCapabilityAvailable('reminders'),
        scanCode: isCapabilityAvailable('camera'),
        scanText: isCapabilityAvailable('camera'),
        ocr: true,
        widgets: isCapabilityAvailable('widgets'),
        liveActivities: isCapabilityAvailable('liveActivities'),
        biometrics: isCapabilityAvailable('biometrics'),
        contacts: isCapabilityAvailable('contacts'),
        health: false,
        healthTypes: [],
        widgetTemplates: ['metric', 'progress', 'checklist', 'timer'],
        media: true,
        data: true,
        share: true,
        open: true,
        print: true,
        keepAwake: true,
        ai: isCapabilityAvailable('ai'),
        speech: isCapabilityAvailable('speech'),
        translate: true,
        alarms: isCapabilityAvailable('alarms'),
        motion: false,
        vision: true
      });
    } else {
      promise = Promise.resolve().then(function () { return mockNativeCall(method, args); });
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
      var errObj = { code: (err && err.code) || 'error', message: (err && err.message) || String(err) };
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
      var prevStrict = !!config.strictBrowserMode;
      config = Object.assign({}, config, msg.config || {});
      if (msg.config && msg.config.insets) {
        config.insets = Object.assign({}, config.insets, msg.config.insets);
      }
      try { localStorage.setItem(STORAGE_CONFIG_KEY, JSON.stringify(config)); } catch (_) {}
      if (prevStrict !== !!config.strictBrowserMode) {
        location.reload();
        return;
      }
      applyDeviceInsets();
    } else if (msg.type === 'requestData') {
      pushDataSnapshot();
    } else if (msg.type === 'clearData') {
      clearProjectData();
    } else if (msg.type === 'resetGrants') {
      sessionGrants = {};
      saveGrants();
      showToast('Permissions', 'Session Grants Reset', 'Capabilities set to Prompt will ask again.');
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
    ensureOverlay();
    postToParent('frameReady', {
      revision: ctx.revision || '',
      widget: mockState.widget,
      activity: mockState.activity
    });
    pushDataSnapshot();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', finalizePreviewMount, { once: true });
  } else {
    finalizePreviewMount();
  }
})();
