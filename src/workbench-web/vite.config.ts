import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
export default defineConfig({plugins:[viteSingleFile()],build:{target:'es2022',assetsInlineLimit:100000000,chunkSizeWarningLimit:1800},server:{host:'127.0.0.1',port:4174}});
