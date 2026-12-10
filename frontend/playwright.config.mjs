import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'./e2e', workers:1, retries:0, timeout:120000, expect:{timeout:20000},
  reporter:[['list'],['json',{outputFile:'../docs/preuves/a3/playwright.json'}]],
  outputDir:'../docs/preuves/a3/browser-artifacts',
  use:{baseURL:process.env.ATELIER_TEST_URL, channel:'msedge', viewport:{width:1440,height:1000}, trace:'retain-on-failure', screenshot:'only-on-failure'}
});
