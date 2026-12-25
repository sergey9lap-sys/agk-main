import {expedition} from './expedition-analytics.mjs';
import { build } from 'vite';
import { readFile, writeFile, mkdir, rm, access, readdir, copyFile, cp } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { withAnalytics } from './analytics.mjs';
import { withCampaignConsent } from './campaign-consent.mjs';
import { withLoader, errorPage, themedSites } from './delivery-surfaces.mjs';
import { withRussianTypography } from '../sites/shared/russian-typography.js';
import {optimizeCampaign} from './optimize-campaign.mjs';
import {webinarContent,thanksPage,variants,esc} from './web121126-content.mjs';
import {preparePremiumSurfaces,shortWebinar,withPremiumConsent,withWebinarAnalytics} from './premium-surfaces.mjs';
import {campaignThanks} from './campaign-thanks.mjs';
import {prepareWebinarRegistration} from './webinar-registration.mjs';
import {applyAutoweb} from './autoweb/autoweb-patch.mjs';
import {applyShortAutoweb} from './autoweb/short-autoweb.mjs';
import {importedProducts,prepareImportedProduct} from './imported-products.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const edition = process.argv[2];
if (!['com', 'ru'].includes(edition)) throw new Error('Use build:com or build:ru');
const registry = JSON.parse(await readFile(resolve(root, 'sites.json'), 'utf8'));
const staticRoots = JSON.parse(await readFile(resolve(root, 'static-roots.json'), 'utf8'));
const staticSource = staticRoots[edition];
if (staticSource && !/^sites\/[a-z0-9-]+$/.test(staticSource)) throw new Error('Invalid static root');
async function staticFiles(directory, prefix = '') {
  const files = [];
  for (const entry of await readdir(directory, { withFileTypes: true })) {
    const name = prefix + entry.name;
    if (entry.isSymbolicLink()) throw new Error('Static roots cannot contain symlinks');
    if (entry.isDirectory()) files.push(...await staticFiles(resolve(directory, entry.name), name + '/'));
    else if (entry.isFile()) files.push(name);
  }
  return files;
}
const output = resolve(root, 'dist', edition);
// The only recursive cleanup targets are these two generated output directories.
if (![resolve(root, 'dist/com'), resolve(root, 'dist/ru')].includes(output)) throw new Error('Unsafe output');
const routes = new Set(Object.keys(registry));
for (const [slug, site] of Object.entries(registry)) {
  if (!/^[a-z0-9]+(?:[-_][a-z0-9]+)*$/.test(slug)) throw new Error('Invalid slug');
  if (site.source && (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(site.source) || !registry[site.source] || registry[site.source].source)) throw new Error('Invalid shared source');
  const config = site.editions?.[edition];
  if (!Object.hasOwn(site.editions ?? {}, edition)) continue;
  if (!config || typeof config !== 'object') throw new Error('Invalid edition config');
  const hasWidgetConfig = ['widgetId', 'scriptId'].some(key => config[key] !== undefined);
  if (hasWidgetConfig && (!/^\d+$/.test(config.widgetId) || !/^[a-f0-9]+$/.test(config.scriptId))) throw new Error('Invalid widget config');
  if (config.successPath !== undefined && !/^\/[a-z0-9/-]+\/$/.test(config.successPath)) throw new Error('Invalid success path');
  if ((site.confirmationAliases?.length ?? 0) > 0 && (!hasWidgetConfig || config.successPath === undefined)) throw new Error('Confirmation aliases require widget config and success path');
  const editionConfirmation = site.editionConfirmationPaths?.[edition];
  for (const [alias, source] of Object.entries(site.editionStaticAliases?.[edition] ?? {})) {
    if (!/^[a-z0-9-]+$/.test(alias) || !/^[a-z0-9-]+$/.test(source) || alias === source || config.successPath !== `/${slug}/${alias}/`) {
      throw new Error('Invalid nested static confirmation alias');
    }
  }
  if (editionConfirmation !== undefined && (!/^[a-z0-9-]+$/.test(editionConfirmation) || !hasWidgetConfig || config.successPath !== `/${slug}/${editionConfirmation}/`)) {
    throw new Error('Edition confirmation requires a widget and matching nested success path');
  }
  for (const alias of site.confirmationAliases ?? []) {
    if (!/^[a-z0-9-]+$/.test(alias) || routes.has(alias)) throw new Error(`Duplicate or invalid route: ${alias}`);
    routes.add(alias);
  }
}
const importedFiles = staticSource ? await staticFiles(resolve(root, staticSource)) : [];
for (const file of importedFiles) {
  if (routes.has(file.split('/')[0])) throw new Error(`Static route conflicts with registered site: ${file}`);
}
await rm(output, { recursive: true, force: true });
await mkdir(output, { recursive: true });
for (const [slug, site] of Object.entries(registry)) {
  const config = site.editions[edition];
  if (!Object.hasOwn(site.editions, edition)) continue;
  const siteRoot = resolve(root, 'sites', site.source ?? slug);
  if(site.prebuilt === true){
    const exported=resolve(siteRoot,'export');
    await staticFiles(exported);
    await cp(exported,resolve(output,slug),{recursive:true});
    if(slug==='reccurent' && edition==='ru'){
      const preview=resolve(output,'reccurent-preview');
      await cp(resolve(siteRoot,'preview'),preview,{recursive:true});
      const entry=resolve(preview,'index.html');
      const html=(await readFile(entry,'utf8')).replace(/<div class="cookie" data-cookie[^>]*>[\s\S]*?<\/div>/g,'');
      const consent=withPremiumConsent(html,edition,{slug,webinar:true,theme:'consultation'});
      await writeFile(entry,withAnalytics(consent,edition,{consentCookie:'agk_cookie_consent_reccurent'}));
    }
    if(slug==='reccurent' && edition==='com'){
      await cp(resolve(siteRoot,'preview'),resolve(output,slug),{recursive:true});
    }
    if(['reccurent','mk-mm','catalog','mf_may2027'].includes(slug)){
      for(const rel of await staticFiles(resolve(output,slug))){
        if(!['index.html','thanks/index.html','spasibo/index.html'].includes(rel))continue;
        const page=resolve(output,slug,rel);
        // Replace legacy inline tracking and its consent notice together.
        const html=(await readFile(page,'utf8'))
          .replace(/<!-- Yandex\.Metrika counter -->[\s\S]*?<!-- \/Yandex\.Metrika counter -->/g,'')
          .replace(/<noscript><div><img src="https:\/\/mc\.yandex\.ru\/watch\/110484880"[\s\S]*?<\/noscript>/g,'')
          .replace(/<div class="cookie" data-cookie[^>]*>[\s\S]*?<\/div>/g,'');
        if(html.includes('mc.yandex.ru/metrika')||html.includes('fbevents.js'))throw Error('Existing tracking: '+page);
        const consent=withPremiumConsent(html,edition,{slug,webinar:true,theme:'consultation'});
        await writeFile(page,withAnalytics(consent,edition,{consentCookie:'agk_cookie_consent_'+slug}));
      }
    }
    if(slug==='reccurent' && edition==='ru') await (await import('./reccurent-preview.mjs')).connectPreview(output);
    if(slug==='expedition'){
      const path=config.successPath;
      const folder=resolve(output,slug,edition==='ru'?'spasibo':'thanks');
      if(path!=='/expedition/'+(edition==='ru'?'spasibo':'thanks')+'/')throw Error('Invalid expedition route');
      await mkdir(folder,{recursive:true});
      await writeFile(resolve(folder,'index.html'),expedition(await readFile(resolve(siteRoot,'confirmation.html'),'utf8'),edition,true));
      const entry=resolve(output,slug,'index.html');
      const landing=await readFile(entry,'utf8');
      await writeFile(entry,expedition((edition==='com'?landing.replace('ea86db1d647cea579096f97cd35ac83d79e4f894','b93925f34c80ecbbc644409e5d7a3c8277fc4963').replace('script?id=1706710','script?id=1706717'):landing).replace('id="registration"', 'id="registration" data-success-path="'+path+'"'),edition));
    }
    if(slug==='premium-programs')await preparePremiumSurfaces(resolve(output,slug),edition);
    if(importedProducts.includes(slug))await prepareImportedProduct(resolve(output,slug),edition,slug);
    continue;
  }
  const base = `/${slug}/`;
  const assetPaths = html => html.replace(/((?:src|href)=["'])\/(?!\/)/g, `$1${base}`);
  const webinar=slug==='web121126'||site.source==='web121126';
  const editionHtml = html => {const result=html
    .replaceAll('%%WEB_TITLE%%',webinar?esc(variants[config.audience||'universal'].title):'')
    .replaceAll('%%WEB_CONTENT%%',webinar?(config.short?shortWebinar(webinarContent(config)):webinarContent(config)).replace(/((?:src|srcset)=["'])\/(?!\/)/g,`$1${base}`).replace(/, \/media\//g,`, ${base}media/`):'')
    .replaceAll('%%SALE_WIDGETS%%', JSON.stringify(config.saleWidgets ?? null).replaceAll('<','\\u003c'))
    .replaceAll('%%SALE_OFFER_LINK%%', config.saleOffer ? `<a href="${config.saleOffer}" target="_blank" rel="noopener">Оферта</a>` : '')
    .replaceAll('%%WIDGET_ID%%', config.widgetId ?? '')
    .replaceAll('%%SCRIPT_ID%%', config.scriptId ?? '')
    .replaceAll('%%SUCCESS_PATH%%', config.successPath ?? '')
    .replaceAll('%%COOKIE_SERVICES%%', edition === 'com' && ['clients', 'mkclients', 'praktikum', 'expert', 'sales'].includes(slug) ? 'Яндекс.Метрика, Meta Pixel и формы GetCourse' : 'Яндекс.Метрика и формы GetCourse');
    return webinar||['mentor-consultation','archetype','november','sale2026'].includes(slug)?withRussianTypography(result):result;
  };
  const analytics = html => ['clients', 'mkclients', 'praktikum', 'expert', 'sales', 'sale2026', 'november'].includes(slug)
    ? withAnalytics(html, edition, { includeMetaPixel: true, consentCookie: `agk_cookie_consent_${slug}` })
    : html;
  const aliases = site.confirmationAliases ?? [];
  const editionConfirmation = site.editionConfirmationPaths?.[edition];
  const confirmation = aliases.length || editionConfirmation
    ? analytics(assetPaths(editionHtml(await readFile(resolve(siteRoot, 'src/thank-you.html'), 'utf8'))))
    : null;
  await build({
    configFile: false, root: siteRoot, base,
    build: { outDir: resolve(output, slug), emptyOutDir: true },
    plugins: [{
      name: 'agk-edition',
      transformIndexHtml: { order: 'pre', handler: editionHtml },
    }],
  });
  const landingPath = resolve(output, slug, 'index.html');
  let landing = withLoader(analytics(await readFile(landingPath, 'utf8')),slug);
  if(webinar)landing=withWebinarAnalytics(landing,edition,slug);
  if(slug==='consultation')landing=withAnalytics(withPremiumConsent(landing,edition,{slug,webinar:true,theme:'consultation'}),edition,{includeMetaPixel:true,consentCookie:`agk_cookie_consent_${slug}`});
  if (slug === 'november' || site.source === 'november') {
    const source = await readFile(resolve(siteRoot, 'index.html'), 'utf8');
    const contract = source.match(/<!-- THESIS:[\s\S]*?-->/)?.[0];
    if (!contract) throw new Error('November requires its design contract');
    landing = landing.replace(/<body[^>]*>/, match => match + '\n' + contract);
  }
  await writeFile(landingPath, landing);
  if(webinar){
    await prepareWebinarRegistration({output,root,slug,config,edition});
    for(const end of ['thanks','spasibo']){const folder=resolve(output,slug,end);await mkdir(folder,{recursive:true});const html=withRussianTypography(thanksPage(config,slug));await writeFile(resolve(folder,'index.html'),withWebinarAnalytics(html,edition,slug));}
    await writeFile(resolve(output,slug,'404.html'),`<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/${slug}/webinar.css"><title>Страница не найдена</title></head><body><main class="wrap error-page"><p class="error-code">404</p><h1>Здесь пока нет страницы</h1><p>Вернитесь к программе бесплатного вебинара.</p><a class="button" href="/${slug}/">На страницу вебинара</a></main></body></html>`);
    await writeFile(resolve(output,slug,'.htaccess'),`ErrorDocument 404 /${slug}/404.html\n`);
  }
  if(slug==='november'||site.source==='november'){
    landing=await optimizeCampaign(landing,siteRoot,output,slug);
    landing=withCampaignConsent(landing,slug,edition);
    await writeFile(landingPath,landing);
    for(const alias of ['thanks','spasibo']){
      const folder=resolve(output,slug,alias);await mkdir(folder,{recursive:true});
      const html=withRussianTypography(campaignThanks(slug));
      await writeFile(resolve(folder,'index.html'),withAnalytics(withPremiumConsent(html,edition,{slug,webinar:true}),edition,{includeMetaPixel:true,consentCookie:`agk_cookie_consent_${slug}`}));
    }
  }
  if(config.saleWidgets){
    for(const [key,widget] of Object.entries(config.saleWidgets)){
      if(!/^(1|2|3|help)$/.test(key)||!/^\d+$/.test(widget.widgetId)||!/^[a-f0-9]{40}$/.test(widget.scriptId))throw Error('Invalid sale widget');
      const formDir=resolve(output,slug,'forms',key);await mkdir(formDir,{recursive:true});
      await writeFile(resolve(formDir,'index.html'),`<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>${widget.title}</title><style>html,body{margin:0;padding:0;background:#fff;color:#142024}#widget{width:100%;min-height:100px}iframe{display:block;max-width:100%;border:0}</style><script src="../../widget-context.js"></script></head><body><div id="widget"><script id="${widget.scriptId}" src="https://agkedu.getcourse.ru/pl/lite/widget/script?id=${widget.widgetId}"></script></div><script src="../../widget-embed.js"></script></body></html>`);
    }
  }
  if(site.source === 'november'){
    await writeFile(resolve(output,slug,'404.html'),errorPage(slug));
    await writeFile(resolve(output,slug,'.htaccess'),`ErrorDocument 404 /${slug}/404.html\n`);
  }
  if(themedSites.includes(slug)){
    await writeFile(resolve(output,slug,'404.html'),errorPage(slug));
    await writeFile(resolve(output,slug,'.htaccess'),`ErrorDocument 404 /${slug}/404.html\n`);
  }
  if (slug === 'archetype') {
    let notice = await readFile(resolve(siteRoot, 'src/cookie-notice.html'), 'utf8');
    if(edition==='com')notice=notice.replace('Яндекс Метрику','Яндекс Метрику и Meta Pixel');
    const html = withAnalytics(await readFile(landingPath, 'utf8'), edition, {
      includeMetaPixel: edition==='com', consentCookie: 'agk_cookie_consent_archetype',
    }).replace('</head>', '<link rel="stylesheet" href="/archetype/cookie-consent.css"></head>')
      .replace('</body>', `${notice}<script src="/archetype/cookie-consent.js" defer></script></body>`);
    await writeFile(landingPath, html);
  }
  if (slug === 'mentor-consultation') {
    let notice = await readFile(resolve(siteRoot, 'src/cookie-notice.html'), 'utf8');
    if(edition==='com')notice=notice.replace('Яндекс Метрику','Яндекс Метрику и Meta Pixel');
    const html = withAnalytics(await readFile(landingPath, 'utf8'), edition, {
      includeMetaPixel: edition==='com', consentCookie: 'agk_cookie_consent_mentor_consultation',
    }).replace('</head>', '<link rel="stylesheet" href="/mentor-consultation/cookie-consent.css"></head>')
      .replace('</nav></div></div><div class="wrap footer-bottom">', '<button class="cookie-settings" type="button" data-cookie-settings>Настройки cookie</button></nav></div></div><div class="wrap footer-bottom">')
      .replace('</body>', `${notice}<script src="/mentor-consultation/cookie-consent.js" defer></script></body>`);
    await writeFile(landingPath, withRussianTypography(html));
  }
  if (slug === 'sales') {
    // Each visible form has an isolated document: the official script ID is
    // never duplicated in one document, and no analytics PageView is doubled.
    const embedPath = resolve(output, slug, 'registration/index.html');
    await writeFile(embedPath, editionHtml(await readFile(embedPath, 'utf8')));
  }
  if (['expert', 'sales'].includes(slug)) {
    // Public confirmation HTML bypasses Vite's transformIndexHtml hook.
    // Apply the same edition and consent-gated analytics before the RU alias copy.
    const thanksPath = resolve(output, slug, 'thanks/index.html');
    await writeFile(thanksPath, analytics(editionHtml(await readFile(thanksPath, 'utf8'))));
  }
  if (confirmation) {
    // Public CSS is copied as-is by Vite: scope its font URLs to this site too.
    const cssPath = resolve(output, slug, 'thank-you.css');
    const css = await readFile(cssPath, 'utf8');
    await writeFile(cssPath, css.replace(/url\((["'])\/(?!\/)/g, `url($1${base}`));
  }
  for (const alias of aliases) {
    await mkdir(resolve(output, alias), { recursive: true });
    await writeFile(resolve(output, alias, 'index.html'), confirmation);
    await mkdir(resolve(output, slug, alias), { recursive: true });
    await writeFile(resolve(output, slug, alias, 'index.html'), confirmation);
  }
  if (editionConfirmation) {
    await mkdir(resolve(output, slug, editionConfirmation), { recursive: true });
    await writeFile(resolve(output, slug, editionConfirmation, 'index.html'), confirmation);
  }
  // Static forms can reserve an edition-specific confirmation before a widget exists.
  // Both paths are nested one level below this site, so relative assets stay valid.
  for (const [alias, source] of Object.entries(site.editionStaticAliases?.[edition] ?? {})) {
    const target = resolve(output, slug, alias, 'index.html');
    try { await access(target); throw new Error(`Output collision: ${target}`); }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    await mkdir(dirname(target), { recursive: true });
    await copyFile(resolve(output, slug, source, 'index.html'), target);
  }
}
// Copy the archived RU site byte-for-byte, including its directory routing rules.
for (const file of importedFiles) {
  const target = resolve(output, file);
  try { await access(target); throw new Error(`Output collision: ${file}`); }
  catch (error) { if (error.code !== 'ENOENT') throw error; }
  await mkdir(dirname(target), { recursive: true });
  const source = resolve(root, staticSource, file);
  if (edition === 'com' && ['method-fest/index.html', 'method-fest/thanks/index.html'].includes(file)) {
    const slug = 'method-fest';
    const landing = withPremiumConsent(await readFile(source, 'utf8'), edition, { slug, webinar: true });
    await writeFile(target, withAnalytics(landing, edition, { consentCookie: 'agk_cookie_consent_method-fest' }));
  } else {
    await copyFile(source, target);
  }
}
// COM still has no homepage. Preserve an imported 404 page if supplied later.
if (!importedFiles.includes('404.html')) await writeFile(resolve(output, '404.html'), errorPage());
await applyAutoweb(output);
await applyShortAutoweb(output);
if (edition === 'ru') {
  const dir = resolve(output, 'web121126');
  await copyFile(resolve(root, 'sites/fest-com-static/method-fest/metric-client.js'), resolve(dir, 'metric-client.js'));
  for (const file of ['index.html', 'registration/index.html']) {
    const path = resolve(dir, file);
    const html = await readFile(path, 'utf8');
    const wrapper = file.startsWith('registration/') ? ' data-wrapper="1"' : '';
    const tag = `<script src="/web121126/metric-client.js" data-counter="110484880" data-consent="agk_cookie_consent_web121126"${wrapper}></script>`;
    if (!html.includes('</head>')) throw Error('Missing webinar head: '+file);
    await writeFile(path, html.replace('</head>', tag+'</head>'));
  }
}
console.log(`AGK ${edition}: ${output}`);
