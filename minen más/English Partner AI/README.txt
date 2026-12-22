English Partner AI - Windows + Android PWA prototype

IMPORTANT: This is a web app, not a compiled APK or EXE. It must be hosted on HTTPS for microphone permissions on Android and PWA installation. Opening index.html as a local file may not work. You can deploy these files to your own HTTPS static host (for example GitHub Pages or Netlify). On Windows, localhost can be used for testing with a local web server.

Open the hosted HTTPS URL in Chrome/Edge on Windows or Chrome on Android. Use browser menu > Install app / Add to Home screen. Enter your OpenAI API key in the app. It is not saved; localStorage holds only the practice profile. Speech recognition depends on browser and platform services. AI calls require internet and paid OpenAI API balance.

SECURITY: This quick personal prototype sends the API key directly from the browser to OpenAI. Do not publish the key, share an open browser session, or use on shared devices. For a production release, use a backend proxy with authentication and a strict server-side quota. The in-app token/cost hard cap is not implemented. Browser local storage is not synced across devices. The CEFR level is an informal difficulty estimate, not a validated assessment.
