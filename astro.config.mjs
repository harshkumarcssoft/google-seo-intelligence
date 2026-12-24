import { defineConfig } from 'astro/config';
const base = process.env.BASE_PATH || '/';
export default defineConfig({ output: 'static', base, trailingSlash: 'always', site: process.env.SITE_URL || 'http://localhost:4321', devToolbar: { enabled: false } });
