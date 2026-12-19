import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// Vite 开发服务器配置：固定在 5173 端口，与后端 main.py 的 CORS 白名单对齐
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    strictPort: true,
  },
});
