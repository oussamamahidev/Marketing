const fs=require('node:fs'),path=require('node:path');
const {chromium}=require(process.cwd()+'/frontend/node_modules/playwright');
const root=path.resolve(__dirname,'..'),origin='http://127.0.0.1:5174';
const hist='11111111-0000-4000-8000-000000000004';
const day=new Date(Date.now()-86400000).toISOString().slice(0,10);
const dates='?from='+day+'&through='+day;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const p=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:2,reducedMotion:'reduce'});
 p.setDefaultTimeout(12000);
 const click=name=>p.getByRole('button',{name,exact:true}).click();
 const goto=route=>p.goto(origin+route,{waitUntil:'networkidle'});
 const capture=async (name,desc,anchor)=>{
   if(anchor) await anchor.first().evaluate(e=>e.scrollIntoView({block:'center'}));
   await p.evaluate(()=>document.fonts.ready);
   await p.waitForTimeout(480);
   if(!await p.locator('body').innerText())throw Error('Empty view');
   await p.screenshot({path:path.join(root,'assets/screenshots',name+'.png'),animations:'disabled'});
   const url=new URL(p.url());
   const route=url.pathname.replace(/[a-f0-9-]{36}/g,'{id}');
   console.log(name,route,(await p.locator('body').innerText()).slice(-150));
   fs.appendFileSync(root+'/evidence/screenshot-manifest.md','| '+name+'.png | '+route+' | '+desc+' | '+(url.port==='5174'?'Demo, synthetic':'Local public')+' | Captured |\n');
 };
 try {
 if(!process.argv[2]) fs.writeFileSync(root+'/evidence/screenshot-manifest.md','# Chrome capture · 1440 × 900 at 2×\n\n| File | Route | Scenario and visible state | Source | Status |\n|---|---|---|---|---|\n');
 if(!process.argv[2]){
 await goto('/dashboard');
 await p.getByText(/DEMO · Simulated/).waitFor();
 if(!await p.getByText(/DEMO · Simulated/).isVisible()) throw Error('Demo required');
 await capture('02-dashboard','Seller session and overview');
 await goto('/connections');
 await p.getByText('Atlas Studio · Demo MAD',{exact:true}).first().waitFor();
 await capture('03-connection','Connected fixture and account');
 await goto('/campaigns/new');
 await p.getByLabel('Advertising account').selectOption('act_simulated');
 await capture('04-account','Selected MAD account');
 await click('Continue');
 const bag=p.getByRole('button',{name:/Atlas travel bag/}).first();
 await bag.click();
 await capture('05-product','Chosen travel bag',bag);
 await click('Choose creative');
 await capture('06-creative','Product-specific creative');
 await click('Continue');
 await p.getByLabel('Daily budget (MAD)').fill('75.00');
 await capture('07-budget','Daily spend requested in MAD');
 await click('Generate proposal');
 await p.getByRole('button',{name:'Request approval'}).waitFor();
 await capture('08-proposal','Generated campaign and advertising copy',p.getByRole('heading',{name:/Made for everyday life/}));
 await click('Request approval');
 await capture('09-review','Explicit approval request confirmation');
 await click('Confirm approval request');
 await click('Approve this proposal');
 await capture('10-approval','Decision before confirmation');
 await click('Confirm decision');
 await p.getByRole('link',{name:'Review publication'}).click();
 await click('Confirm publication');
 await capture('11-confirm','Separate publication confirmation');
 await click('Publish paused campaign');
 await p.getByText('Publication confirmed. Activation is a separate action.').waitFor();
 await capture('12-result','Successful simulated publication',p.getByText('Publication confirmed. Activation is a separate action.'));
 const id=p.url().match(/proposals\/([a-f0-9-]+)/)[1];
 await goto('/campaigns/'+id);
 await p.getByLabel('Campaign business state: paused',{exact:true}).waitFor();
 await capture('13-detail','Paused campaign read back');
 await goto('/campaigns');
 await capture('14-list','List after publication',p.locator('main table'));
 }
 if(!process.argv[2]||process.argv[2]==='analytics'){
 await goto('/analytics/'+hist+dates);
 await p.getByText('Delivery, with its context.').waitFor();
 await capture('15-analytics','Single completed UTC day');
 console.log((await p.locator('main').innerText()).slice(-1300));
 await capture('16-profit','Economics of fulfilled orders',p.getByText('Delivery, with its context.'));
 await goto('/campaigns/'+hist+dates);
 const rec=p.locator('main h3').last();
 await capture('17-advice','Saved diagnosis in history',rec);
 }
 if(!process.argv[2]||process.argv[2]==='assistant'||process.argv[2]==='analytics'){
 const thread=await p.evaluate(async()=>{
 const s=await (await fetch('/demo/session',{method:'POST',headers:{'X-Atlas-Demo':'1'}})).json();
 return (await (await fetch('/api/v1/assistant/threads',{method:'POST',headers:{Authorization:'Bearer '+s.token}})).json()).thread_id;
 });
 await goto('/assistant/'+thread+'?campaign_id='+hist);
 await p.getByLabel('Your request').fill('Explain this campaign');
 await p.getByRole('button',{name:/Send focused request/}).click();
 const done=p.getByRole('heading',{name:'Operation completed'});
 await done.waitFor();
 await capture('18-assistant','Completed explain_campaign operation',done);
 }
 await goto('/admin');
 await p.getByText('This space is restricted').waitFor();
 await capture('19-denied','Access denied to non-administrator');
 await p.goto('http://127.0.0.1:8000/docs',{waitUntil:'networkidle'});
 await p.locator('.swagger-ui .opblock').first().waitFor();
 await capture('20-swagger','API schema and operations');
 }catch(e){console.error(e.message.slice(0,300));process.exitCode=1}
 finally{await browser.close()}
})();
