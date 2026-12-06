# Web application

See ../../README.md for local setup. This React/TypeScript application uses a typed
API client, TanStack Query, HashRouter and PDF.js. Vite proxies /api to local backend
port 8001. Static GitHub Pages builds use the explicit recorded-demo branch in api.ts;
there is no public live backend. Run npm ci and npm run build in this directory.
Browser workflow tests require both local services and a fresh workspace access key.
