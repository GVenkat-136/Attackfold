// Backend auth routes. They are on the web app's own address: Vite proxies /api
// in development, and a reverse proxy does the same when deployed.
export const GOOGLE_LOGIN_PATH = "/api/v1/auth/google/login";
export const ME_PATH = "/api/v1/auth/me";
export const LOGOUT_PATH = "/api/v1/auth/logout";
export const LOGOUT_ALL_PATH = "/api/v1/auth/logout-all";
