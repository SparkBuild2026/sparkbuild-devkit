/*
 * SparkBuild Official Browser Runtime (auto-synced from PocketApps).
 * Sources: RuntimeRules.swift, ProjectBrowserRuntime.swift, PocketProtocol.swift, ProjectRuntime.swift.
 * Do not edit manually; regenerate via scripts/sync_sparkbuild_devkit.py.
 */
window.__pocketRuntimeRules = {"descriptions": {"capabilities": "Declare only supported capabilities, without duplicates; declarations do not grant permission or access to another app's data.", "capacity": "The host imposes no quota on project file count or bytes, page count, schema size, record count or bytes, query/batch size, or media count or bytes. Actual device/browser storage and format support still apply.", "embeddedFrames": "Iframe elements are unsupported in project HTML.", "entryDocument": "The entry must be a complete HTML document with a doctype, head, body, closing html tag and viewport metadata.", "fieldItems": "An explicit maxItems must be a positive integer. Omit it for unlimited array length; there is no implicit host limit.", "fieldLength": "An explicit maxLength must be a positive integer. Omit it for unlimited text length; there is no implicit host limit.", "fieldType": "Use a supported field type.", "fieldValue": "Values and defaults must match the field type, required flag and explicitly declared maxLength, maxItems and minimum.", "identifier": "Entity and field identifiers must start with an ASCII letter and contain only ASCII letters, digits, underscores or hyphens; fields cannot use host-owned names.", "indexes": "Indexes must name existing fields or host-owned fields, with asc or desc order when specified.", "insecureResources": "Remote scripts and stylesheets must use https:// URLs; http:// and protocol-relative // URLs cannot load in the App.", "jsonSyntax": "Every JSON source file must contain valid JSON.", "manifest": "Use the declared project format and runtime version; provide a nonempty app name.", "mediaDefault": "A mediaRef default may only be null; stored media references must belong to the current app.", "mediaPayload": "Media payloads must be nonempty valid Base64 data; there is no host byte-size quota.", "migration": "Advance the schema version for changes; preserve existing fields and records. New required fields need a safe default.", "minimum": "An explicit minimum must be finite; numeric values must meet that declared minimum.", "reservedPaths": "pocket.info.json and pocket-runtime/ are reserved for host-generated export support.", "resources": "HTML and schema resource references must have the expected extension and point to existing project files.", "schemaVersion": "Schema versions must be positive integers and match the manifest data version.", "scriptMode": "Use ordinary classic script tags. ES module script tags cannot run in offline file exports.", "scriptSyntax": "Executable JavaScript files and inline script blocks must pass the host JavaScript syntax check.", "sourcePath": "Use safe relative source paths with ASCII letters, digits, underscores, hyphens and directory separators; no traversal, absolute paths or hidden components.", "sources": "Source paths must be unique ignoring case, and the project must contain its entry file."}, "fieldTypes": ["string", "number", "boolean", "stringArray", "mediaRef"], "identifierPattern": "^[A-Za-z][A-Za-z0-9_-]*$", "systemFields": ["createdAt", "id", "revision", "updatedAt"]};
window.__sparkbuildRuntime = {
  initBrowserRuntime: function () {
    (function () {
      if (window.__pocketEnvironment) return;
      var rules = window.__pocketRuntimeRules;
      var native = !!(window.webkit && window.webkit.messageHandlers && window.webkit.messageHandlers.pocket && typeof window.webkit.messageHandlers.pocket.postMessage === 'function');
      var languages = {
        en: ['SparkBuild','Open this project in {app}','This project needs iOS capabilities that this environment cannot provide.','Required capabilities','Keep the project ZIP, open {app} on iPhone, then go to My Apps → Import Project and select the ZIP.','Try again','Close','The project could not start.','Browser storage is unavailable. Allow website storage or import the project into {app}.','Some project data is invalid.','This record no longer exists.','The data has changed. Reload it and try again.','Storage is full. Free up browser storage, or import the project into {app}.','PROJECT ENVIRONMENT'],
        'zh-Hans': ['SparkBuild','在{app}中打开这个作品','这个作品需要当前运行环境无法提供的 iOS 原生能力。','需要的能力','保留工程 ZIP，在 iPhone 打开{app}，进入「我的程序 → 导入工程」，选择该 ZIP。','重试','关闭','作品未能启动。','浏览器存储不可用。请允许网站存储，或将工程导入{app}。','部分工程数据无效。','这条记录已不存在。','数据已发生变化，请重新加载后再试。','存储空间已满，请清理浏览器数据，或将工程导入{app}。','运行环境'],
        'zh-Hant': ['SparkBuild','在 {app} 中開啟這個作品','這個作品需要目前執行環境無法提供的 iOS 原生功能。','需要的功能','保留工程 ZIP，在 iPhone 開啟 {app}，前往「我的程式 → 匯入工程」，選取該 ZIP。','重試','關閉','作品無法啟動。','瀏覽器儲存空間無法使用。請允許網站儲存，或將工程匯入 {app}。','部分工程資料無效。','這筆記錄已不存在。','資料已變更，請重新載入後再試。','儲存空間已滿，請清理瀏覽器資料，或將工程匯入 {app}。','執行環境'],
        ja: ['SparkBuild','この作品を {app} で開く','この作品には、この実行環境では利用できない iOS の機能が必要です。','必要な機能','プロジェクトの ZIP を保存し、iPhone で {app} を開き、「マイアプリ → プロジェクトを読み込む」から ZIP を選択してください。','再試行','閉じる','作品を起動できませんでした。','ブラウザの保存領域を利用できません。サイトの保存を許可するか、{app} に読み込んでください。','プロジェクトのデータが無効です。','このレコードは存在しません。','データが変更されました。再読み込みしてください。','保存領域がいっぱいです。ブラウザのデータを整理するか、{app} に読み込んでください。','実行環境'],
        ko: ['SparkBuild','{app}에서 작품 열기','이 작품에는 현재 실행 환경에서 제공할 수 없는 iOS 기능이 필요합니다.','필요한 기능','프로젝트 ZIP을 보관하고 iPhone에서 {app}을 연 다음 내 앱 → 프로젝트 가져오기에서 ZIP을 선택하세요.','다시 시도','닫기','작품을 시작할 수 없습니다.','브라우저 저장소를 사용할 수 없습니다. 사이트 저장을 허용하거나 {app}으로 가져오세요.','프로젝트 데이터가 올바르지 않습니다.','이 기록이 더 이상 존재하지 않습니다.','데이터가 변경되었습니다. 새로 불러온 후 다시 시도하세요.','저장 공간이 가득 찼습니다. 브라우저 데이터를 정리하거나 {app}으로 가져오세요.','실행 환경'],
        de: ['SparkBuild','Dieses Projekt in {app} öffnen','Dieses Projekt benötigt iOS-Funktionen, die diese Umgebung nicht bereitstellt.','Benötigte Funktionen','Bewahren Sie die Projekt-ZIP auf. Öffnen Sie {app} auf dem iPhone und wählen Sie unter Meine Apps → Projekt importieren die ZIP aus.','Erneut versuchen','Schließen','Das Projekt konnte nicht gestartet werden.','Der Browserspeicher ist nicht verfügbar. Erlauben Sie das Speichern oder importieren Sie das Projekt in {app}.','Einige Projektdaten sind ungültig.','Dieser Datensatz existiert nicht mehr.','Die Daten wurden geändert. Laden Sie sie neu und versuchen Sie es erneut.','Der Speicher ist voll. Bereinigen Sie Browserdaten oder importieren Sie das Projekt in {app}.','LAUFZEITUMGEBUNG'],
        fr: ['SparkBuild','Ouvrir ce projet dans {app}','Ce projet nécessite des fonctions iOS indisponibles dans cet environnement.','Fonctions requises','Conservez le ZIP du projet. Ouvrez {app} sur iPhone, puis Mes apps → Importer un projet et sélectionnez le ZIP.','Réessayer','Fermer','Le projet n’a pas pu démarrer.','Le stockage du navigateur est indisponible. Autorisez-le ou importez le projet dans {app}.','Certaines données du projet sont invalides.','Cet enregistrement n’existe plus.','Les données ont changé. Rechargez-les et réessayez.','Le stockage est plein. Libérez des données du navigateur ou importez le projet dans {app}.','ENVIRONNEMENT']
      };
      function language(raw) {
        raw = (raw || 'en').replace(/_/g, '-').toLowerCase();
        if (raw.startsWith('zh')) return /hant|tw|hk|mo/.test(raw) ? 'zh-Hant' : 'zh-Hans';
        return raw.split('-')[0];
      }
      var lang = native && window.__pocketHostLanguage && languages[language(window.__pocketHostLanguage)] ? language(window.__pocketHostLanguage) : (navigator.languages || [navigator.language]).map(language).find(function (v) { return languages[v]; }) || 'en';
      var copy = languages[lang];
      function t(index) { return copy[index].replace(/\{app\}/g, copy[0]); }
      var capabilityKeys = ['camera','microphone','location','photos','files','notify','calendar','reminders','widgets','liveActivities','biometrics','contacts','healthSteps','healthDistance','healthActiveEnergy','healthHeartRate','healthSleep','healthBodyMass','haptics','ocr','media','health','data','native','ai','speech','translate','alarms','motion','vision'];
      var capabilityNames = {
        en: ['Camera / scanning','Microphone','Location','Photos','Files','Notifications','Calendar','Reminders','Widgets','Live Activities','Face ID / Touch ID','Contacts','Health: steps','Health: distance','Health: active energy','Health: heart rate','Health: sleep','Health: body mass','Haptics','Text recognition','Persistent media','Health data','Project data','iOS native capabilities','AI','Speech recognition','Translation','Alarms and timers','Motion & fitness','Image analysis'],
        'zh-Hans': ['相机／扫码','麦克风','定位','照片','文件','通知','日历','提醒事项','小组件','实时活动','面容 ID／触控 ID','联系人','健康：步数','健康：距离','健康：活动能量','健康：心率','健康：睡眠','健康：体重','触感反馈','文字识别','持久媒体','健康数据','作品数据','iOS 原生能力','AI 功能','语音识别','翻译','闹钟和计时器','运动与健身','图像分析'],
        'zh-Hant': ['相機／掃碼','麥克風','定位','照片','檔案','通知','行事曆','提醒事項','小工具','即時動態','Face ID／Touch ID','聯絡人','健康：步數','健康：距離','健康：活動能量','健康：心率','健康：睡眠','健康：體重','觸覺回饋','文字辨識','持久媒體','健康資料','作品資料','iOS 原生功能','AI 功能','語音辨識','翻譯','鬧鐘與計時器','動作與健身','影像分析'],
        ja: ['カメラ／スキャン','マイク','位置情報','写真','ファイル','通知','カレンダー','リマインダー','ウィジェット','ライブアクティビティ','Face ID／Touch ID','連絡先','ヘルスケア：歩数','ヘルスケア：距離','ヘルスケア：活動エネルギー','ヘルスケア：心拍数','ヘルスケア：睡眠','ヘルスケア：体重','触覚フィードバック','文字認識','メディア保存','ヘルスケアデータ','作品データ','iOS のネイティブ機能','AI 機能','音声認識','翻訳','アラームとタイマー','モーションとフィットネス','画像解析'],
        ko: ['카메라 / 스캔','마이크','위치','사진','파일','알림','캘린더','미리 알림','위젯','실시간 현황','Face ID / Touch ID','연락처','건강: 걸음 수','건강: 거리','건강: 활동 에너지','건강: 심박수','건강: 수면','건강: 체중','햅틱 피드백','문자 인식','미디어 저장','건강 데이터','작품 데이터','iOS 네이티브 기능','AI 기능','음성 인식','번역','알람 및 타이머','동작 및 피트니스','이미지 분석'],
        de: ['Kamera / Scannen','Mikrofon','Standort','Fotos','Dateien','Mitteilungen','Kalender','Erinnerungen','Widgets','Live-Aktivitäten','Face ID / Touch ID','Kontakte','Gesundheit: Schritte','Gesundheit: Strecke','Gesundheit: Aktivitätsenergie','Gesundheit: Herzfrequenz','Gesundheit: Schlaf','Gesundheit: Körpergewicht','Haptik','Texterkennung','Medienspeicher','Gesundheitsdaten','Projektdaten','Native iOS-Funktionen','KI-Funktionen','Spracherkennung','Übersetzung','Wecker und Timer','Bewegung & Fitness','Bildanalyse'],
        fr: ['Appareil photo / scan','Microphone','Localisation','Photos','Fichiers','Notifications','Calendrier','Rappels','Widgets','Activités en direct','Face ID / Touch ID','Contacts','Santé : pas','Santé : distance','Santé : énergie active','Santé : fréquence cardiaque','Santé : sommeil','Santé : poids','Retour haptique','Reconnaissance de texte','Stockage multimédia','Données de santé','Données du projet','Fonctions natives iOS','Fonctions d’IA','Reconnaissance vocale','Traduction','Alarmes et minuteurs','Mouvements et forme','Analyse d’image']
      };
      function capability(key) { var i = capabilityKeys.indexOf(key); return i < 0 ? key : capabilityNames[lang][i]; }
      var manifest, schema, dbPromise, screen, priorFocus, locked = false, capabilityNoticeDismissed = false;
      function show(reason, needs, blocking, detail) {
        // Native failures belong to the App's diagnostics, never browser import guidance.
        if (native || (!blocking && capabilityNoticeDismissed)) return;
        locked = locked || !!blocking;
        if (screen) screen.remove();
        priorFocus = document.activeElement;
        screen = document.createElement('div');
        screen.id = 'pocket-environment';
        screen.setAttribute('role', 'dialog'); screen.setAttribute('aria-modal', 'true'); screen.setAttribute('aria-label', t(1)); screen.lang = lang;
        // Shadow DOM keeps arbitrary project CSS from breaking this host-owned screen.
        var shadow = screen.attachShadow({mode: 'open'});
        shadow.innerHTML = '<style>:host{position:fixed!important;inset:0!important;z-index:2147483647!important;display:grid!important;place-items:center!important;padding:24px!important;background:#e9f3eeeF!important;color:#183c32!important;box-sizing:border-box!important;overflow:auto!important;font:16px/1.6 ui-rounded,"Hiragino Sans GB",sans-serif!important}*{box-sizing:border-box}.card{width:min(100%,520px);margin:auto;background:#fffef8;border:1px solid #c7dbd1;border-radius:28px;padding:clamp(24px,5vw,44px);box-shadow:0 24px 80px #183c3214}.mark{display:grid;place-items:center;width:48px;height:48px;background:#d7f6e7;border-radius:16px;font:30px Georgia,serif;color:#087c57}.eyebrow{margin:24px 0 8px;letter-spacing:.14em;font-size:11px;font-weight:700;color:#51796a}h1{margin:0;font-size:27px;line-height:1.35;letter-spacing:-.025em}p{margin:16px 0}ul{padding-left:22px}.steps{border-top:1px solid #deebe3;padding-top:20px;color:#355d4d}.detail{font-size:13px;overflow-wrap:anywhere;max-height:120px;overflow:auto;color:#64796e}button{font:inherit;cursor:pointer;border-radius:12px;padding:10px 18px;border:1px solid #b6d8c8;background:#e3f5eb;color:#13543c}button:focus-visible{outline:3px solid #13875c;outline-offset:3px}.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:24px}@media(prefers-reduced-motion:no-preference){.card{animation:enter .25s ease-out}@keyframes enter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}}</style><section class="card"><div class="mark" aria-hidden="true">✦</div><div class="eyebrow"></div><h1 id="pocket-env-title"></h1><p class="reason"></p><div class="needs"></div><p class="steps"></p><p class="detail"></p><div class="actions"></div></section>';
        shadow.querySelector('.eyebrow').textContent = t(13);
        shadow.querySelector('h1').textContent = t(1);
        shadow.querySelector('.reason').textContent = reason;
        shadow.querySelector('.steps').textContent = t(4);
        shadow.querySelector('.detail').textContent = detail || '';
        if (needs && needs.length) {
          var label = document.createElement('strong'); label.textContent = t(3); shadow.querySelector('.needs').appendChild(label);
          var list = document.createElement('ul'); needs.forEach(function (key) { var item = document.createElement('li'); item.textContent = capability(key); list.appendChild(item); }); shadow.querySelector('.needs').appendChild(list);
        }
        var retry = document.createElement('button'); retry.textContent = t(5); retry.onclick = function () { location.reload(); }; shadow.querySelector('.actions').appendChild(retry);
        function dismiss() {
          capabilityNoticeDismissed = true;
          screen.remove(); screen = null;
          if (priorFocus && priorFocus.focus) priorFocus.focus();
        }
        if (!locked) { var close = document.createElement('button'); close.textContent = t(6); close.onclick = dismiss; shadow.querySelector('.actions').appendChild(close); }
        var pendingScreen=screen;
        function mountScreen(){if(screen!==pendingScreen)return;document.body.appendChild(pendingScreen);retry.focus();}
        if(document.body)mountScreen();else document.addEventListener('DOMContentLoaded',mountScreen,{once:true});
        screen.addEventListener('keydown', function (event) {
          if (event.key === 'Escape' && !locked) { event.preventDefault(); dismiss(); return; }
          if (event.key === 'Tab') { var buttons = Array.from(shadow.querySelectorAll('button')), active = shadow.activeElement; if (event.shiftKey && active === buttons[0]) { event.preventDefault(); buttons.at(-1).focus(); } else if (!event.shiftKey && active === buttons.at(-1)) { event.preventDefault(); buttons[0].focus(); } }
        });
      }
      // Local JSON fetches need the same file:// fallback as the project loader.
      if (!native && location.protocol === 'file:' && window.__pocketExport) {
        var originalFetch=window.fetch;
        window.fetch=function(input,options) {
          try {
            var url=new URL(typeof input==='string'||input instanceof URL?String(input):input.url,location.href),root=window.__pocketExport.root || new URL('.',location.href).href;
            var method=(options && options.method) || (input && input.method) || 'GET';
            if(method.toUpperCase()==='GET' && url.href.startsWith(root)) {
              var path=decodeURIComponent(url.pathname.slice(new URL(root).pathname.length));
              if(Object.hasOwn(window.__pocketExport.resources,path))return Promise.resolve(new Response(window.__pocketExport.resources[path],{headers:{'Content-Type':path.endsWith('.json')?'application/json':'text/html; charset=utf-8'}}));
            }
          } catch (_) {}
          return originalFetch.apply(window,arguments);
        };
      }
      function error(code, index) { var e = new Error(t(index)); e.code = code; return e; }
      function unsupported(method) {
        var prefix = method.split('.')[0], key = {audio:'microphone',auth:'biometrics',activities:'liveActivities',scan:'camera'}[prefix] || prefix;
        show(t(2), [key], false);
        var failure = error('unavailable', 2); failure.pocketCapabilityUnavailable = true; return failure;
      }
      function openDB() {
        if (dbPromise) return dbPromise;
        dbPromise = new Promise(function (resolve, reject) {
          function fallback() {
            try {
              if (!navigator.locks || typeof navigator.locks.request !== 'function') throw Error();
              var key='pocket-probe-'+Date.now(); localStorage.setItem(key,'1'); localStorage.removeItem(key);
              resolve({local:true});
            } catch (_) { reject(error('unavailable',8)); }
          }
          var request;
          try { request = indexedDB.open('pocket-project-' + window.__pocketExport.id, 1); } catch (_) { fallback(); return; }
          request.onupgradeneeded = function () { request.result.createObjectStore('project'); };
          request.onerror = fallback;
          request.onblocked = function() { request.onsuccess=function(){request.result.close();}; fallback(); };
          request.onsuccess = function () { var db = request.result; db.onversionchange = function () { db.close(); dbPromise = null; }; resolve(db); };
        });
        return dbPromise;
      }
      function ruleError(rule, path, actual) {
        var failure = error('validationFailed', 9);
        failure.message = path + ': ' + rules.descriptions[rule] + (actual == null ? '' : ' (' + actual + ')');
        return failure;
      }
      function validateSchema(value) {
        if (!Number.isSafeInteger(value.version) || value.version <= 0) throw ruleError('schemaVersion', 'schema.version', value.version);
        var identifier = new RegExp(rules.identifierPattern);
        Object.keys(value.entities).forEach(function (name) {
          if (!identifier.test(name)) throw ruleError('identifier', name, name);
          var fields = value.entities[name].fields;
          Object.keys(fields).forEach(function (key) {
            var field = fields[key], path = name + '.' + key;
            if (!identifier.test(key) || rules.systemFields.includes(key)) throw ruleError('identifier', path, key);
            if (!rules.fieldTypes.includes(field.type)) throw ruleError('fieldType', path + '.type', field.type);
            if (field.maxLength != null && (!Number.isSafeInteger(field.maxLength) || field.maxLength <= 0)) throw ruleError('fieldLength', path + '.maxLength', field.maxLength);
            if (field.maxItems != null && (!Number.isSafeInteger(field.maxItems) || field.maxItems <= 0)) throw ruleError('fieldItems', path + '.maxItems', field.maxItems);
            if (field.minimum != null && !Number.isFinite(field.minimum)) throw ruleError('minimum', path + '.minimum', field.minimum);
            if (Object.hasOwn(field,'default') && !valid(field.default,field)) throw ruleError('fieldValue', path + '.default', field.type);
            if (field.type === 'mediaRef' && field.default != null) throw ruleError('mediaDefault', path + '.default');
          });
          (value.entities[name].indexes || []).forEach(function(index) {
            if (!index.fields.length || !index.fields.every(function(k){return Object.hasOwn(fields,k) || rules.systemFields.includes(k);}) || (index.order != null && !['asc','desc'].includes(index.order))) throw ruleError('indexes', name + '.indexes');
          });
        });
      }
      function clone(value) { return JSON.parse(JSON.stringify(value)); }
      function valid(value, field) {
        if (value === null && !field.required) return true;
        switch (field.type) {
          case 'string': return typeof value === 'string' && (field.maxLength == null || Array.from(value).length <= field.maxLength);
          case 'number': return typeof value === 'number' && Number.isFinite(value) && value >= (field.minimum == null ? -Number.MAX_VALUE : field.minimum);
          case 'boolean': return typeof value === 'boolean';
          case 'stringArray': return Array.isArray(value) && (field.maxItems == null || value.length <= field.maxItems) && Array.from(value).every(function (v) { return typeof v === 'string' && (field.maxLength == null || Array.from(v).length <= field.maxLength); });
          case 'mediaRef': return value === null && !field.required;
          default: return false;
        }
      }
      var system = rules.systemFields;
      function entity(name) { if (!schema || !Object.hasOwn(schema.entities, name)) throw error('validationFailed', 9); return schema.entities[name]; }
      function recordID(raw) {
        if(typeof raw !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(raw))throw error('invalid',9);
        return raw.toLowerCase();
      }
      function uuid() {
        if (crypto.randomUUID) return crypto.randomUUID();
        var b = crypto.getRandomValues(new Uint8Array(16)); b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
        var s = Array.from(b, function (x) { return x.toString(16).padStart(2,'0'); }).join(''); return s.slice(0,8)+'-'+s.slice(8,12)+'-'+s.slice(12,16)+'-'+s.slice(16,20)+'-'+s.slice(20);
      }
      function mutate(state, op) {
        if (!op || op.appID != null || op.appId != null || !['create','update','remove'].includes(op.type)) throw error('invalid', 9);
        var fields = entity(op.entity).fields, storedFields = state.schema.entities[op.entity].fields, rows = (Object.hasOwn(state.entities,op.entity) ? state.entities[op.entity] : (state.entities[op.entity] = [])), row;
        if (op.type === 'create') row = {id:uuid(),createdAt:new Date().toISOString(),updatedAt:new Date().toISOString(),revision:1};
        else {
          var wantedID=recordID(op.id);
          row = rows.find(function (r) { return r.id === wantedID; }); if (!row) throw error('invalid', 10);
          if (!Number.isInteger(op.expectedRevision) || op.expectedRevision !== row.revision) throw error('conflict', 11);
          if (op.type === 'remove') { rows.splice(rows.indexOf(row), 1); return {id:row.id,removed:true}; }
          row.revision++; row.updatedAt = new Date().toISOString();
        }
        if (!op.values || typeof op.values !== 'object' || Array.isArray(op.values)) throw error('invalid', 9);
        Object.keys(op.values).forEach(function (key) {
          if (!Object.hasOwn(fields,key)) throw error('validationFailed', 9);
          if (fields[key].type === 'mediaRef' && op.values[key] !== null) throw unsupported('media.save');
          if (!valid(op.values[key], fields[key])) throw ruleError('fieldValue', key, JSON.stringify(fields[key]));
          row[key] = clone(op.values[key]);
        });
        Object.keys(storedFields).forEach(function (key) {
          var field = storedFields[key]; if (!Object.hasOwn(row,key) && Object.hasOwn(field,'default')) row[key] = clone(field.default);
          if (field.required && (!Object.hasOwn(row,key) || row[key] === null)) throw ruleError('fieldValue', key, 'required');
        });
        if (op.type === 'create') rows.push(row);
        return clone(row);
      }
      function execute(state, method, args) {
        if (!args || args.appID != null || args.appId != null) throw error('invalid', 9);
        if (method === 'data.batch' || ['data.create','data.update','data.remove'].includes(method)) {
          var ops = method === 'data.batch' ? args.operations : [Object.assign({},args,{type:method.slice(5)})];
          if (!Array.isArray(ops) || !ops.length) throw error('invalid', 9);
          var items = ops.map(function (op) { return mutate(state, op); }); state.generation++;
          return method === 'data.batch' ? {items:items} : items[0];
        }
        var fields = entity(args.entity).fields, rows = Object.hasOwn(state.entities,args.entity) ? state.entities[args.entity] : [];
        if (method === 'data.get') { var wantedID=recordID(args.id), row = rows.find(function (r) { return r.id === wantedID; }); if (!row) throw error('invalid',10); return clone(row); }
        if (method !== 'data.query') throw error('invalid',9);
        var where = args.where || {}, order = args.orderBy || {}, field = order.field || 'createdAt', direction = order.direction || 'desc', limit = args.limit == null ? 50 : args.limit;
        function known(key) { return Object.hasOwn(fields,key) || system.includes(key); }
        if (typeof where !== 'object' || Array.isArray(where) || !Object.keys(where).every(known) || !known(field) || !['asc','desc'].includes(direction) || !Number.isInteger(limit) || limit < 1) throw error('invalid',9);
        var signature = JSON.stringify([args.entity,Object.keys(where).sort().map(function(k){return [k,where[k]];}),field,direction,limit]), offset = 0;
        if (args.cursor) { var cursor; try { cursor = JSON.parse(decodeURIComponent(args.cursor)); } catch (_) { throw error('conflict',11); } if (cursor.generation !== state.generation || cursor.signature !== signature || !Number.isInteger(cursor.offset) || cursor.offset < 0) throw error('conflict',11); offset = cursor.offset; }
        var selected = rows.filter(function (row) { return Object.keys(where).every(function (key) { return JSON.stringify(row[key] == null ? null : row[key]) === JSON.stringify(where[key]); }); });
        selected.sort(function(a,b) { var x=a[field],y=b[field], result=x===y?0:x==null?-1:y==null?1:x<y?-1:1; return (direction==='desc'?-result:result) || a.id.localeCompare(b.id); });
        var next = offset + limit;
        return {items:clone(selected.slice(offset,next)),nextCursor:next < selected.length ? encodeURIComponent(JSON.stringify({generation:state.generation,signature:signature,offset:next})) : null};
      }
      function canonical(value) {
        if (value === null || typeof value !== 'object') return JSON.stringify(value);
        if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
        return '{' + Object.keys(value).sort().map(function(k){return JSON.stringify(k)+':'+canonical(value[k]);}).join(',') + '}';
      }
      function accepts(next,old) {
        if(next.version < old.version) return false;
        if(next.version === old.version) return canonical(next) === canonical(old);
        return Object.keys(old.entities).every(function(name) {
          var before=old.entities[name],after=Object.hasOwn(next.entities,name)?next.entities[name]:null;
          return after && Object.keys(before.fields).every(function(key){return canonical(before.fields[key])===canonical(after.fields[key]);}) && Object.keys(after.fields).every(function(key){var f=after.fields[key];return Object.hasOwn(before.fields,key)||!f.required||Object.hasOwn(f,'default');});
        });
      }
      function reconcile(state) {
        if (!state || !state.schema || !state.entities || typeof state.entities !== 'object') throw error('unavailable',8);
        if (canonical(state.schema) === canonical(schema)) return false;
        if (accepts(state.schema,schema)) return false; // Older compatible source never downgrades records.
        if (!accepts(schema,state.schema)) throw ruleError('migration','schema','stored v'+state.schema.version+', proposed v'+schema.version);
        Object.keys(schema.entities).forEach(function(name) {
          (Object.hasOwn(state.entities,name)?state.entities[name]:[]).forEach(function(row) {
            Object.keys(schema.entities[name].fields).forEach(function(key) {var f=schema.entities[name].fields[key];if(!Object.hasOwn(row,key)&&Object.hasOwn(f,'default'))row[key]=clone(f.default);});
          });
        });
        state.schema=schema; state.generation++;
        return true;
      }
      async function dataCall(method, args) {
        try {
          var db = await openDB();
          if (db.local) {
            var key='pocket-project-'+window.__pocketExport.id;
            // Web Locks serialize read/modify/write across tabs when IndexedDB is
            // unavailable for local files. Never fall back to volatile memory.
            return await navigator.locks.request(key,function() {
              var raw=localStorage.getItem(key),state;
              try { state=raw?JSON.parse(raw):{generation:0,entities:{},schema:schema}; } catch (_) { throw error('unavailable',8); }
              var upgraded=reconcile(state),result=execute(state,method,args);
              if(upgraded || !raw || !['data.get','data.query'].includes(method))localStorage.setItem(key,JSON.stringify(state));
              return result;
            });
          }
          return await new Promise(function (resolve, reject) {
            // Reads also publish additive schema upgrades in the same transaction.
            var writing = !['data.get','data.query'].includes(method), tx = db.transaction('project','readwrite'), store = tx.objectStore('project'), request = store.get('state'), result, failure;
            request.onsuccess = function () {
              try {
                var state = request.result || {generation:0,entities:{},schema:schema};
                var upgraded = reconcile(state);
                result = execute(state,method,args); if(writing || upgraded || !request.result) store.put(state,'state');
              } catch(e) { failure=e; tx.abort(); }
            };
            tx.oncomplete=function(){resolve(result);}; tx.onabort=tx.onerror=function(){reject(failure || (tx.error && tx.error.name === 'QuotaExceededError' ? error('quotaExceeded',12) : error('unavailable',8)));};
          });
        } catch (e) { if (e.code === 'unavailable' || e.code === 'quotaExceeded' || ['QuotaExceededError','SecurityError','InvalidStateError','UnknownError'].includes(e.name)) show(t(e.code === 'quotaExceeded' || e.name === 'QuotaExceededError'?12:8), [], true); throw e; }
      }
      var wakeLock = null;
      function browserCall(method, args) {
        args = args || {};
        if (method === 'share') {
          if (args.files && args.files.length) return Promise.reject(unsupported(method));
          var shared = {title: args.title, text: args.text, url: args.url};
          if (navigator.share) return navigator.share(shared).then(function () { return {completed:true}; }, function () { return {completed:false}; });
          var copy = [args.text, args.url].filter(Boolean).join('\n');
          return navigator.clipboard ? navigator.clipboard.writeText(copy).then(function () { return {completed:true,copied:true}; }) : Promise.reject(unsupported(method));
        }
        if (method === 'open') { window.open(args.url, '_blank', 'noopener'); return Promise.resolve({opened:true}); }
        if (method === 'print') { window.print(); return Promise.resolve({printed:true}); }
        if (method === 'screen.keepAwake') {
          if (!navigator.wakeLock) return Promise.resolve({keepAwake:false});
          if (args.enabled === false) { var held = wakeLock; wakeLock = null; return (held ? held.release() : Promise.resolve()).then(function () { return {keepAwake:false}; }); }
          return navigator.wakeLock.request('screen').then(function (lock) { wakeLock = lock; return {keepAwake:true}; }, function () { return {keepAwake:false}; });
        }
        return null;
      }
      window.__pocketBrowserCall = function (method,args) {
        if(native) return Promise.reject(unsupported(method));
        if (method.startsWith('data.')) return dataCall(method,args);
        if (method === 'capabilities') return Promise.resolve({haptics:false,reminders:false,scanCode:false,scanText:false,ocr:false,widgets:false,liveActivities:false,biometrics:false,contacts:false,health:false,healthTypes:[],widgetTemplates:[],media:false,data:true,share:!!(navigator.share || navigator.clipboard),open:true,print:true,keepAwake:!!navigator.wakeLock,speech:false,translate:false,alarms:false,motion:false,vision:false});
        var fallback = browserCall(method,args);
        return fallback || Promise.reject(unsupported(method));
      };
      if (!native) {
        window.addEventListener('error', function(e) { if (!screen && !(e.error && e.error.pocketCapabilityUnavailable)) show(t(7),[],true,e.message || ''); });
        window.addEventListener('unhandledrejection', function(e) { if (!screen && !(e.reason && e.reason.pocketCapabilityUnavailable)) show(t(7),[],true,e.reason && e.reason.message || String(e.reason)); });
      }
      window.__pocketEnvironment = {
        native:native,
        get blocked() { return !native && locked; },
        preflight:function(needs) { if(!native && needs.length) {show(t(2),Array.from(new Set(needs)),false);return false;}return true; },
        configure:async function (value, dataSchema) {
          manifest=value; schema=dataSchema; if (schema) validateSchema(schema);
          if(native) return true;
          var declared=manifest.capabilities || {};
          var needs=[].concat(declared.required || [],declared.optional || [],window.__pocketExport && window.__pocketExport.nativeCapabilities || []);
          if(needs.length && !screen) show(t(2),Array.from(new Set(needs)),false);
          if(schema) { try { await openDB(); if (Object.keys(schema.entities).length) await dataCall('data.query',{entity:Object.keys(schema.entities)[0],limit:1}); } catch(e) { show(e.message || t(8),[],true);return false; } }
          return true;
        },
        unavailable:function(method,message) { var prefix=method.split('.')[0],key={audio:'microphone',auth:'biometrics',activities:'liveActivities',scan:'camera'}[prefix] || prefix; show(message || t(2),[key],false); },
        failed:function(message,source) { show(t(7),[],true,(source?source+' · ':'')+message); }
      };
      if(window.__pocketExport) window.__pocketEnvironment.preflight(window.__pocketExport.nativeCapabilities || []);
    })();
  },
  initPocketSDK: function () {
    (function () {
      if (window.Pocket) return;

      function PocketError(code, message) {
        this.name = "PocketError";
        this.code = code || "unavailable";
        this.message = message || "Request failed.";
      }
      PocketError.prototype = Object.create(Error.prototype);
      PocketError.prototype.constructor = PocketError;

      function call(method, args) {
        return new Promise(function (resolve, reject) {
          var messaging = window.webkit && window.webkit.messageHandlers;
          var pocket = messaging && messaging.pocket;
          if (!pocket || typeof pocket.postMessage !== "function") {
            if (window.__pocketBrowserCall) {
              Promise.resolve(window.__pocketBrowserCall(method, args || {})).then(resolve, reject);
            } else { reject(new PocketError("unavailable", "This capability is unavailable in this environment.")); }
            return;
          }
          var reply;
          try {
            reply = pocket.postMessage({ method: method, args: args || {} });
          } catch (error) {
            reject(new PocketError("unavailable", "This capability is unavailable in this environment."));
            return;
          }
          Promise.resolve(reply).then(function (payload) {
            if (!payload || payload.ok !== true) {
              reject(new PocketError(payload && payload.code, payload && payload.message));
              return;
            }
            resolve(payload.result == null ? {} : payload.result);
          }).catch(function () {
            reject(new PocketError("unavailable", "Request failed."));
          });
        });
      }

      function blobFromBase64(base64, mime) {
        var binary = atob(base64);
        var bytes = new Uint8Array(binary.length);
        for (var index = 0; index < binary.length; index += 1) {
          bytes[index] = binary.charCodeAt(index);
        }
        return URL.createObjectURL(new Blob([bytes], { type: mime || "application/octet-stream" }));
      }

      function decorate(value) {
        if (!value || typeof value !== "object") return value;
        if (Object.prototype.toString.call(value.images) === "[object Array]") {
          var listed = Object.assign({}, value);
          listed.images = value.images.map(decorate);
          return listed;
        }
        if (Object.prototype.toString.call(value.items) === "[object Array]") {
          var collection = Object.assign({}, value);
          collection.items = value.items.map(decorate);
          return collection;
        }
        if (typeof value.url === "string" && value.url.indexOf("pocket-media://") === 0) {
          var saved = Object.assign({}, value);
          saved.blobURL = saved.url; // Keep existing generated pages compatible.
          saved.dataUrl = saved.url;
          delete saved.base64;
          return saved;
        }
        if (typeof value.base64 !== "string" || !value.base64) return value;
        var copy = Object.assign({}, value);
        copy.blobURL = blobFromBase64(copy.base64, copy.mime);
        delete copy.base64;
        return copy;
      }

      function dataURLParts(value) {
        var text = String(value || "");
        var marker = text.indexOf(",");
        if (text.slice(0, 5) !== "data:" || marker < 0) {
          return { base64: text, mime: "application/octet-stream" };
        }
        var meta = text.slice(5, marker);
        var mime = meta.split(";")[0] || "application/octet-stream";
        return { base64: text.slice(marker + 1), mime: mime };
      }

      function readBlob(blob) {
        return new Promise(function (resolve, reject) {
          var reader = new FileReader();
          reader.onload = function () {
            resolve(dataURLParts(reader.result));
          };
          reader.onerror = function () {
            reject(new PocketError("invalid", "Could not read content."));
          };
          reader.readAsDataURL(blob);
        });
      }

      function encodePayload(input) {
        if (!input) return Promise.reject(new PocketError("invalid", "Nothing to save."));
        var nativeURL = typeof input === "string" ? input : (input.url || input.blobURL || input.dataUrl);
        if (typeof nativeURL === "string" && nativeURL.indexOf("pocket-media://") === 0) {
          var parts = nativeURL.match(new RegExp("^pocket-media://[^/]+/([0-9a-f-]{36})$", "i"));
          if (!parts) return Promise.reject(new PocketError("invalid", "Invalid media URL."));
          return call("media.read", { id: parts[1] });
        }
        if (typeof input === "string") return Promise.resolve(dataURLParts(input));
        if (typeof input.dataUrl === "string" && input.dataUrl.indexOf("data:") === 0) return Promise.resolve(dataURLParts(input.dataUrl));
        if (typeof input.base64 === "string" && input.base64) {
          return Promise.resolve({ base64: input.base64, mime: input.mime || "application/octet-stream" });
        }
        if (typeof input.blobURL === "string" && input.blobURL) {
          return fetch(input.blobURL).then(function (response) {
            return response.blob();
          }).then(readBlob).then(function (encoded) {
            encoded.mime = input.mime || encoded.mime;
            return encoded;
          });
        }
        if (typeof Blob === "function" && input instanceof Blob) return readBlob(input);
        return Promise.reject(new PocketError("invalid", "Nothing to save."));
      }

      window.PocketError = PocketError;
      function mediaID(value) {
        if (value && typeof value === "object") return value.id;
        var text = String(value || ""), match = text.match(new RegExp("^pocket-media://[^/]+/([0-9a-f-]{36})$", "i"));
        return match ? match[1] : text;
      }
      function imageArgs(image) {
        var id = mediaID(image);
        if (/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id || "")) return Promise.resolve({ id: id });
        return encodePayload(image).then(function (encoded) { return { base64: encoded.base64, mime: encoded.mime }; });
      }
      window.Pocket = {
        share: function (options) {
          var args = typeof options === "string" ? { text: options } : Object.assign({}, options || {});
          if (Array.isArray(args.files)) args.files = args.files.map(mediaID);
          return call("share", args);
        },
        open: function (url) { return call("open", { url: String(url || "") }); },
        print: function () { return call("print", {}); },
        screen: {
          keepAwake: function (enabled) { return call("screen.keepAwake", { enabled: enabled !== false }); }
        },
        speech: {
          transcribe: function (options) {
            var args = Object.assign({}, options || {});
            if (args.media != null) args.media = mediaID(args.media);
            return call("speech.transcribe", args);
          }
        },
        translate: function (input, options) {
          var args = Object.assign({}, options || {});
          if (Array.isArray(input)) args.texts = input; else if (typeof input === "string") args.text = input; else Object.assign(args, input || {});
          return call("translate", args);
        },
        alarms: {
          schedule: function (options) { return call("alarms.schedule", options); },
          timer: function (options) { return call("alarms.timer", options); },
          list: function () { return call("alarms.list", {}); },
          cancel: function (id) { return call("alarms.cancel", { id: mediaID(id) }); },
          pause: function (id) { return call("alarms.pause", { id: mediaID(id) }); },
          resume: function (id) { return call("alarms.resume", { id: mediaID(id) }); }
        },
        vision: {
          analyze: function (image, options) {
            return imageArgs(image).then(function (args) {
              if (options && options.features) args.features = options.features;
              return call("vision.analyze", args);
            });
          },
          removeBackground: function (image) { return imageArgs(image).then(function (args) { return call("vision.removeBackground", args).then(decorate); }); },
          straightenDocument: function (image) { return imageArgs(image).then(function (args) { return call("vision.straightenDocument", args).then(decorate); }); }
        },
        camera: {
          takePhoto: function (options) {
            return call("camera.takePhoto", options).then(decorate);
          },
          recordVideo: function (options) {
            return call("camera.recordVideo", options).then(decorate);
          }
        },
        audio: {
          record: function (options) {
            return call("audio.record", options).then(decorate);
          }
        },
        media: {
          list: function () { return call("media.list", {}).then(decorate); },
          get: function (id) { return call("media.read", { id: id }).then(decorate); },
          remove: function (id) { return call("media.remove", { id: id }); },
          save: function (input, options) {
            return encodePayload(input).then(function (encoded) {
              if (options && options.name) encoded.name = options.name;
              return call("media.save", encoded).then(decorate);
            });
          }
        },
        photos: {
          pick: function (options) {
            return call("photos.pick", options).then(decorate);
          },
          save: function (image) {
            return encodePayload(image).then(function (encoded) {
              return call("photos.save", encoded);
            });
          }
        },
        files: {
          pick: function () {
            return call("files.pick", {}).then(decorate);
          },
          exportPDF: function (options) {
            return call("files.exportPDF", { name: options && options.name });
          },
          export: function (file) {
            var payload = { name: file && file.name, mime: file && file.mime };
            if (file && file.text != null) payload.text = String(file.text);
            if (file && file.base64) {
              payload.base64 = file.base64;
              return call("files.export", payload);
            }
            if (file && typeof Blob === "function" && file instanceof Blob) {
              return readBlob(file).then(function (encoded) {
                payload.base64 = encoded.base64;
                payload.mime = payload.mime || encoded.mime;
                return call("files.export", payload);
              });
            }
            if (file && (file.blobURL || file.url || file.dataUrl) && payload.text == null) {
              return encodePayload(file).then(function (encoded) {
                payload.base64 = encoded.base64;
                payload.mime = payload.mime || encoded.mime;
                return call("files.export", payload);
              });
            }
            return call("files.export", payload);
          }
        },
        notify: {
          schedule: function (options) {
            return call("notify.schedule", options);
          },
          cancel: function (id) {
            var value = typeof id === "string" ? id : (id && id.id);
            return call("notify.cancel", { id: value });
          }
        },
        calendar: {
          add: function (options) {
            return call("calendar.add", options);
          }
        },
        ai: {
          chat: function (options) {
            return call("ai.chat", typeof options === "string" ? { prompt: options } : options);
          }
        },
        capabilities: function () { return call("capabilities", {}); },
        data: {
          create: function (entity, values) { return call("data.create", {entity:entity,values:values}); },
          get: function (entity, id) { return call("data.get", {entity:entity,id:id}); },
          query: function (entity, options) { var args=Object.assign({},options||{});args.entity=entity;return call("data.query",args); },
          update: function (entity, id, values, options) { return call("data.update", {entity:entity,id:id,values:values,expectedRevision:options&&options.expectedRevision}); },
          remove: function (entity, id, options) { return call("data.remove", {entity:entity,id:id,expectedRevision:options&&options.expectedRevision}); },
          batch: function (operations) { return call("data.batch", {operations:operations}); }
        },
        auth: {
          available: function () { return call("auth.available", {}); },
          authenticate: function (options) { return call("auth.authenticate", options); }
        },
        contacts: {
          pick: function (options) { return call("contacts.pick", options); }
        },
        haptics: {
          play: function (style) { return call("haptics.play", { style: style || "selection" }); }
        },
        reminders: {
          add: function (options) { return call("reminders.add", options); },
          list: function () { return call("reminders.list", {}); },
          complete: function (id, completed) { return call("reminders.complete", { id: id, completed: completed == null ? true : completed }); },
          remove: function (id) { return call("reminders.remove", { id: id }); }
        },
        scan: {
          code: function () { return call("scan.code", {}); },
          text: function () { return call("scan.text", {}); }
        },
        ocr: {
          recognize: function (image) { return encodePayload(image).then(function (encoded) { return call("ocr.recognize", encoded); }); }
        },
        widgets: {
          get: function () { return call("widgets.get", {}); },
          set: function (card, options) {
            var args = { card: card };
            if (options && options.expectedRevision != null) args.expectedRevision = options.expectedRevision;
            if (options && options.expectedGeneration != null) args.expectedGeneration = options.expectedGeneration;
            return call("widgets.set", args);
          },
          clear: function () { return call("widgets.clear", {}); }
        },
        activities: {
          start: function (card) { return call("activities.start", { card: card }); },
          update: function (card) { return call("activities.update", { card: card }); },
          end: function () { return call("activities.end", {}); }
        }
      };
    })();
  },
  initDocumentLoader: function () {
    (function () {
      var configuration = window.__pocketDocument;
      function notify(value) {
        try { window.webkit.messageHandlers.pocketDiagnostics.postMessage(value); } catch (_) {}
      }
      function failed(error) {
        notify({kind:'projectFailed',message:error.message || String(error),source:'index.html'});
        window.__pocketEnvironment.failed(error.message || String(error),'index.html');
      }
      function domReady() {
        var allowed = configuration.manifest.runtime.allowsPageZoom === true;
        var viewports = Array.from(document.head.querySelectorAll('meta[name="viewport" i]'));
        var viewport = viewports[0] || document.createElement('meta');
        viewport.name = 'viewport';
        var options = (viewport.content || '').split(/[,;]/).map(function(value){return value.trim();}).filter(function(value){
          return value && !/^(width|initial-scale|minimum-scale|maximum-scale|user-scalable|viewport-fit)\s*=/i.test(value);
        });
        options.unshift('width=device-width','initial-scale=1','viewport-fit=cover');
        options.push(allowed ? 'user-scalable=yes' : 'minimum-scale=1, maximum-scale=1, user-scalable=no');
        viewport.content = options.join(', ');
        if (!viewport.parentNode) document.head.appendChild(viewport);
        viewports.slice(1).forEach(function(value){value.remove();});
        // Pages sit edge to edge under the status bar and the host's top-right capsule; earlier rules let projects override.
        var hosted = !!(window.__pocketEnvironment && window.__pocketEnvironment.native);
        var layout = document.createElement('style');
        layout.id = 'pocket-layout';
        layout.textContent = ':root{--pocket-safe-top:env(safe-area-inset-top,0px);--pocket-safe-bottom:env(safe-area-inset-bottom,0px);--pocket-safe-left:env(safe-area-inset-left,0px);--pocket-safe-right:env(safe-area-inset-right,0px);'
          + (hosted ? '--pocket-capsule-top:calc(env(safe-area-inset-top,0px) + 6px);--pocket-capsule-height:32px;--pocket-capsule-width:var(--pocket-host-capsule-width,87px);--pocket-capsule-right:8px;--pocket-content-top:calc(env(safe-area-inset-top,0px) + 48px)}'
                    : '--pocket-capsule-top:0px;--pocket-capsule-height:0px;--pocket-capsule-width:0px;--pocket-capsule-right:0px;--pocket-content-top:calc(env(safe-area-inset-top,0px) + 16px)}');
        document.head.insertBefore(layout, document.head.firstChild);
        if (!allowed) {
          var style=document.createElement('style');style.textContent='html { touch-action: pan-x pan-y; }';document.head.appendChild(style);
        }
        return window.__pocketDocumentReady.then(function(ok){
          if (!ok) return;
          window.__pocketProjectReady=true;
          window.dispatchEvent(new CustomEvent('pocket:ready'));
          notify({kind:'projectReady'});
        });
      }
      try {
        window.__pocketDocumentReady = window.__pocketEnvironment.configure(configuration.manifest,configuration.schema);
        // Attach a rejection handler immediately, before business code or DOM readiness.
        window.__pocketDocumentReady.catch(failed);
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',function(){domReady().catch(failed);},{once:true});
        else domReady().catch(failed);
      } catch(error) { failed(error); }
    })();
  }
};
if (window.__pocketAutoBoot !== false) {
  window.__sparkbuildRuntime.initBrowserRuntime();
  window.__sparkbuildRuntime.initPocketSDK();
  window.__sparkbuildRuntime.initDocumentLoader();
}
