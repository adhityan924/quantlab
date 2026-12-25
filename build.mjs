import { build } from 'esbuild'
await build({entryPoints:['src/app.jsx'], external:['/geist.woff2'],bundle:true, minify:true, jsx:'automatic',
  outfile:'web/app.js',legalComments:'inline',target:'es2022',logLevel:'info'})
