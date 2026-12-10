import fs from 'node:fs';
const lock=JSON.parse(fs.readFileSync('package-lock.json','utf8'));
fs.writeFileSync('dist/build-info.json',JSON.stringify({node:process.version,npm:process.env.npm_config_user_agent,
  dependances:Object.fromEntries(['vite','typescript','@playwright/test'].map(n=>[n,lock.packages['node_modules/'+n].version]))},null,2));
