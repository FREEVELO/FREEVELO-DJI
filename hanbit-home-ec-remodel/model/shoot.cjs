const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 } });
  p.on('console', m => console.log('console:', m.text()));
  p.on('pageerror', e => console.log('ERR', e.message));
  for (const v of process.argv.slice(2)) {
    await p.goto(`http://localhost:8765/scene.html?view=${v}`);
    await p.waitForFunction('window.__done === true', null, { timeout: 180000 });
    await p.locator('canvas').screenshot({ path: `out/${v}.png` });
    console.log('ok', v);
  }
  await b.close();
})();
