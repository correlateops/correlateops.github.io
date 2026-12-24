const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const root = path.resolve(__dirname,'..','docs');
const saves = path.resolve(__dirname,'..','output','playwright');
const docs = fs.readdirSync(root).filter(f=>f.endsWith(".html"));
const mime = {'.html':'text/html;charset=utf-8','.css':'text/css','.js':'application/javascript','.svg':'image/svg+xml','.png':'image/png'};
const assets = new Set(fs.readdirSync(root).filter(f=>mime[path.extname(f)]));
const server = http.createServer((req,res)=>{
  const filename = new URL(req.url,'http://127.0.0.1').pathname.slice(1) || 'index.html';
  if (!assets.has(filename)) return res.writeHead(404).end();
  res.writeHead(200,{'Content-Type':mime[path.extname(filename)]});
  res.end(fs.readFileSync(path.join(root,filename)));
});
async function run(){
  fs.mkdirSync(saves, {recursive:true});
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const origin='http://127.0.0.1:'+server.address().port+'/';
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  const errors = [];
  let checked=0;
  try {
    async function pageFor(opts) {
      const p=await browser.newPage({permissions:['clipboard-read','clipboard-write'],...opts});
      p.setDefaultTimeout(4000);
      p.on('pageerror',err=>errors.push(err.message));
      p.on('response',resp=>{if(resp.status()>=400)errors.push([resp.url(),resp.status()])});
      await p.route('**/*',route=>{
        const url=route.request().url();
        if (url.startsWith(origin)||url.startsWith(pathToFileURL(root).href+'/')) return route.continue();
        errors.push('Third-party request: '+url);
        return route.abort();
      });
      return p;
    }
    const p = await pageFor({});
    for (const [width, height, scheme] of [[1440,940,'light'], [390,844,'dark'], [320,756,'light'], [1024,840,'dark'], [768,1024,'light']]) {
      await p.setViewportSize({width,height});
      await p.emulateMedia({colorScheme:scheme});
      for (const file of docs) {
        await p.goto(origin+file);
        await p.evaluate(()=>document.fonts.ready);
        const overflow=await p.evaluate(()=>{
          const overs=[...document.querySelectorAll('header,.columns,main,aside,article,article p,article li,footer,figure,.bar,.selector,.command,.trace,nav,.top,.sample')].filter(e=>e.clientWidth>0 && e.scrollWidth>e.clientWidth+1);
          return [document.documentElement.scrollWidth>innerWidth,...overs.map(e=>e.tagName+'.'+e.className)];
        });
        if(overflow.length>1||overflow[0]) errors.push([file,width,overflow]);
        assert.equal(await p.locator('h1').count(),1);
        if(file!=='index.html')assert(await p.locator('#find').isVisible());
        if (['go.html','php.html','index.html','php-investigation.html','go-rules.html'].includes(file) && [1440,390,320].includes(width)) {
          await p.screenshot({path:path.join(saves,file.slice(0,-5)+'-'+width+'.png')});
        }
        checked++;
      }
      console.log(width+'px layout checks complete, '+errors.length+' issues');
    }
    for (const [width,scheme] of [[1440,'light'],[375,'dark']]) {
      await p.setViewportSize({width,height:872});
      await p.emulateMedia({colorScheme:scheme});
      await p.goto(origin);
      await p.getByText('Laravel Go',{exact:true}).first().click();
      assert.equal(await p.locator('#docs').getAttribute('href'),'go.html');
      assert.equal(await p.locator('#guide').getAttribute('href'),'go.html#installation');
      assert.equal(await p.locator('#capture').getAttribute('href'),'go-capture.html#investigate-events');
      assert.equal(await p.locator('#alert').getAttribute('href'),'go.html#check-capture-and-alerting');
      await p.locator('#copy').click();
      await p.waitForFunction(()=>document.querySelector('#status').textContent==='Copied');
      assert.equal(await p.evaluate(()=>navigator.clipboard.readText()),'go get github.com/correlateops/laravel-go@latest');
      await p.locator('#open').click();
      assert(await p.locator('dialog').isVisible());
      await p.keyboard.press('Escape');
      assert.equal(await p.evaluate(()=>document.activeElement.id),'open');
      await p.locator('.trace button').nth(1).click();
      assert.match(await p.locator('#insight').textContent(),/287/);
      await p.locator('#docs').click();
      await p.waitForURL(origin+'go.html');
      assert.equal(await p.locator('.edition a').first().textContent(),'Laravel Go');
      assert.equal(await p.locator('.contents').evaluate(el=>el.open),width>944);
      await p.locator('.sample button').first().click();
      await p.waitForFunction(()=>document.querySelector('.sample button').textContent==='Copied');
      assert.equal(await p.evaluate(()=>navigator.clipboard.readText()),'go get github.com/correlateops/laravel-go@v0.1.1');
      await p.locator('#find').focus();
      await p.keyboard.press('Enter');
      await p.locator('#query').fill('zzunmatched000');
      assert.match(await p.locator('#count').textContent(),/No results/);
      await p.locator('#query').fill('webhooks');
      await p.screenshot({path:path.join(saves,'search-'+width+'.png')});
      assert.equal(await p.locator('#results a').first().getAttribute('href'),'go-webhooks.html');
      await p.keyboard.press('ArrowDown');
      assert.equal(await p.evaluate(()=>document.activeElement.tagName),'A');
      await p.keyboard.press('Escape');
      assert.equal(await p.evaluate(()=>document.activeElement.id),'find');
      await p.keyboard.press('/');
      await p.locator('#query').fill('choose a trigger');
      await p.keyboard.press('Enter');
      await p.waitForURL(origin+'go-rules.html#choose-a-trigger');
      assert(await p.locator('#choose-a-trigger').evaluate(el=>el.getBoundingClientRect().top>=document.querySelector('header').getBoundingClientRect().bottom-1));
      await p.locator('.selector a').first().click();
      await p.waitForURL(origin+'php-rules.html');
      await p.locator('#find').click();
      await p.locator('#query').fill('missing alert');
      await p.keyboard.press('Enter');
      await p.waitForURL(origin+'php-rules.html#investigate-a-missing-alert');
      assert(!(await p.locator('dialog').isVisible()));
      if(width<940) await p.locator('.contents summary').click();
      await p.locator('.chapters a[href="php-faq.html"]').click();
      await p.waitForURL(origin+'php-faq.html');
      await p.locator('.selector a').last().click();
      await p.waitForURL(origin+'go-faq.html');
      await p.locator('.brand').click();
      await p.waitForURL(origin+'index.html?package=go');
      assert.equal(await p.locator('#which').textContent(),'Laravel Go');
      await p.locator('label').first().click();
      await p.locator('#guide').click();
      await p.waitForURL(origin+'php.html#installation');
      await p.locator('article .sample button').first().click();
      await p.waitForFunction(()=>document.querySelector('.sample button').textContent==='Copied');
      assert.match(await p.evaluate(()=>navigator.clipboard.readText()),/^composer require correlateops\/laravel-php/);
      console.log(width+'px controls passed');
    }
    const local=await pageFor({viewport:{width:375,height:720}});
    await local.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{value:undefined}));
    await local.goto(pathToFileURL(path.join(root,'go.html')).href);
    await local.locator('.sample button').first().click();
    assert.match(await local.evaluate(()=>String(window.getSelection())),/go get github\.com/);
    await local.locator('#find').click();
    await local.locator('#query').fill('notifications');
    assert(await local.locator('#results a').count()>0);
    const plain=await pageFor({javaScriptEnabled:false, viewport:{width:320,height:680}});
    await plain.goto(origin+'php.html');
    assert(await plain.locator('.chapters a').first().isVisible());
    assert(await plain.locator('article').isVisible());
    assert(!await plain.locator('#find').isVisible());
    assert.deepEqual(errors,[]);
    console.log(checked+' page / width checks passed; no browser errors, missing assets or external requests');
  } finally {await browser.close()}
}
run().catch(err=>{console.error(err);process.exitCode=1}).finally(()=>server.close());
