// Local browser acceptance. No interception. This creates a simulated paused campaign.
const { chromium } = require(process.cwd() + '/frontend/node_modules/playwright');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage();
  const origin = 'http://127.0.0.1:5174';
  page.setDefaultTimeout(9000);
  page.on('pageerror', (e) => console.log('Browser error', e.name));
  page.on('response', (r) => {
    const u = new URL(r.url());
    if (/^\/(api|demo|meta|health)\//.test(u.pathname))
      console.log(r.status(), r.request().method(), u.pathname);
  });
  const click = async (name) => page.getByRole('button', { name, exact: true }).click();
  try {
    await page.goto(origin + '/connections');
    await page.getByText('Atlas Studio · Demo MAD', { exact: true }).first().waitFor();
    await page.goto(origin + '/campaigns/new');
    await page.getByText(/DEMO · Simulated/).waitFor();
    await page.getByLabel('Advertising account').selectOption('act_simulated');
    await click('Continue');
    await page
      .getByRole('button', { name: /Atlas travel bag/ })
      .first()
      .click();
    await click('Choose creative');
    await click('Continue');
    await page.getByLabel('Daily budget (MAD)').fill('75.00');
    await click('Generate proposal');
    await click('Request approval');
    await click('Confirm approval request');
    await click('Approve this proposal');
    await click('Confirm decision');
    await page.getByRole('link', { name: 'Review publication' }).click();
    await click('Confirm publication');
    await click('Publish paused campaign');
    await page.getByText('Publication confirmed. Activation is a separate action.').waitFor();
    const id = page.url().match(/proposals\/([a-f0-9-]+)/)[1];
    await page.goto(origin + '/campaigns/' + id);
    await page.getByLabel('Campaign business state: paused', { exact: true }).waitFor();
    assert.match(await page.locator('main').innerText(), /PAUSED|Paused/);
    console.log('Confirmed simulated publication and readback.');
  } catch (e) {
    console.error(e.message.slice(0, 320));
    console.error((await page.locator('body').innerText()).slice(-960));
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
