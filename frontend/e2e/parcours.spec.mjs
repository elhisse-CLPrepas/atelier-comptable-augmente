import {test, expect, chromium} from '@playwright/test';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const evidence=path.resolve('../docs/preuves/a3');
async function nav(page,name){await page.getByRole('navigation').getByRole('button',{name:new RegExp(name)}).click();await expect(page.getByRole('heading',{level:1,name,exact:true})).toBeVisible();}
async function saved(page){await expect(page.getByRole('status').filter({hasText:'Enregistré. Le dossier courant'})).toBeVisible();}
async function create(page,title){await page.goto('/');await page.locator('#actor').fill('Relecteur navigateur');await page.getByLabel('Nom du nouveau dossier').fill(title);await page.getByRole('button',{name:'Créer un nouveau dossier',exact:true}).click();await expect(page.getByRole('heading',{level:1,name:'Sources',exact:true})).toBeVisible();await page.getByRole('button',{name:'Charger le cas NOVA-ATELIER',exact:true}).click();await saved(page);}
async function review(page,pid){await page.locator('#record-picker').selectOption(pid);await page.getByLabel('État de lecture').selectOption('relue');await page.getByLabel('Motif / justification').fill('Comparaison avec la source structurée conservée');await page.getByRole('button',{name:'Enregistrer la lecture',exact:true}).click();await saved(page);}
async function decide(page,pid,inclusion,reason,original=''){await page.locator('#decision-picker').selectOption(pid);await page.locator('select[name=inclusion]').selectOption(inclusion);await page.getByLabel('Original si copie').selectOption(original);await page.getByLabel('Motif / justification').fill(reason);await page.getByRole('button',{name:'Confirmer la décision',exact:true}).click();await saved(page);}

test('Cas complet, fermeture du navigateur et reprise persistante',async()=>{
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'lnia-browser-'));
 let context=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:true,baseURL:process.env.ATELIER_TEST_URL,viewport:{width:1440,height:1000}});
 let page=await context.newPage();
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 try{
  await create(page,'NOVA · recette navigateur');
  for(const selector of ['.brand img','.author img']){
   await expect(page.locator(selector)).toBeVisible();
   await expect.poll(()=>page.locator(selector).evaluate(img=>img.complete&&img.naturalWidth>0)).toBe(true);
  }
  await expect(page.getByText('6 pièces de facturation · 3 mouvements bancaires')).toBeVisible();
  const id=await page.evaluate(()=>JSON.parse(localStorage.getItem('lnia-current')));
  const initial=await (await page.request.get('/api/v1/dossiers/'+id)).json();
  expect(initial.decisions).toEqual([]);expect(initial.affectations).toEqual([]);
  await nav(page,'Lecture');for(const pid of ['P01','P02','P03','P04','P05','P06'])await review(page,pid);
  await page.locator('#record-picker').selectOption('P04');
  await expect(page.getByLabel('TTC lu (MAD)')).toHaveValue('970,00');
  await page.screenshot({path:path.join(evidence,'lecture-p04.png'),fullPage:true});
  await nav(page,'Contrôles');
  await decide(page,'P01','incluse','Montants et transcription relus');
  await decide(page,'P02','incluse','Original relu et contrôlé');
  await decide(page,'P03','exclue','Copie confirmée de P02','P02');
  await decide(page,'P04','suspendue','Écart de 10 MAD à clarifier');
  await decide(page,'P05','incluse','Montants relus ; échéance à demander');
  await decide(page,'P06','incluse','Montants et dates relus');
  await page.screenshot({path:path.join(evidence,'controles.png'),fullPage:true});
  await nav(page,'Règlements');
  for(const [movement,piece,amount] of [['B01','P01','1440,00'],['B02','P02','2000,00']]){
    await page.locator('select[name=mouvement_id]').selectOption(movement);await page.locator('select[name=piece_id]').selectOption(piece);
    await page.getByLabel('Montant à affecter (MAD)').fill(amount);await page.getByLabel('Justification du rapprochement').fill('Référence facture et bénéficiaire concordants');
    await page.getByRole('button',{name:'Enregistrer l’affectation',exact:true}).click();await saved(page);
  }
  await nav(page,'Dossier final');
  await expect(page.getByTestId('total-ttc')).toHaveText('6 960,00 MAD');
  await expect(page.getByTestId('total-paid')).toHaveText('3 440,00 MAD');
  await expect(page.getByTestId('total-rest')).toHaveText('3 520,00 MAD');
  await expect(page.getByText(/en retard · 4 jour/i)).toBeVisible();
  await page.screenshot({path:path.join(evidence,'dossier-final.png'),fullPage:true});
  const before=await (await page.request.get('/api/v1/dossiers/'+id)).json();
  expect(before.resultats.totaux.non_affecte_minor).toBe(40000);
  expect(before.donnees.factures.find(f=>f.piece_id==='P05').echeance).toBeNull();
  // A4 : génération, validation déclarative et téléchargement réel depuis l'écran.
  for(const [name,value] of Object.entries({mission:2,sources:4,anomalies:4,affectations:4,synthese:3,tracabilite:3}))
    await page.locator(`form[data-form=export] input[name=${name}]`).fill(String(value));
  for(const name of ['fidelite','sans_double_compte','ecarts_conserves','paiements_justifies','concordance'])
    await page.locator(`form[data-form=export] input[name=${name}]`).check();
  await page.getByLabel('Motif de l’export').fill('Relecture du scénario navigateur A4');
  await page.getByRole('button',{name:'Produire les exports',exact:true}).click();await saved(page);
  const afterExport=await (await page.request.get('/api/v1/dossiers/'+id)).json();
  expect(afterExport.dossier_revision).toBe(before.dossier_revision);expect(afterExport.exports).toHaveLength(1);
  const downloadPromise=page.waitForEvent('download');await page.getByRole('link',{name:'Télécharger le ZIP',exact:true}).click();
  const download=await downloadPromise;expect(download.suggestedFilename()).toContain('.zip');
  const target=path.resolve('../docs/preuves/a4/telechargement-navigateur.zip');await download.saveAs(target);
  await page.screenshot({path:path.resolve('../docs/preuves/a4/dossier-final-exports.png'),fullPage:true});
  await context.close();
  context=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:true,baseURL:process.env.ATELIER_TEST_URL,viewport:{width:1440,height:1000}});
  page=await context.newPage();await page.goto('/');
  await expect(page.getByRole('heading',{level:1,name:'Dossier final',exact:true})).toBeVisible();
  await expect(page.getByTestId('total-rest')).toHaveText('3 520,00 MAD');
  await expect(page.locator('#actor')).toHaveValue('Relecteur navigateur');
  const after=await (await page.request.get('/api/v1/dossiers/'+id)).json();
  expect(after.dossier_revision).toBe(before.dossier_revision);expect(after.resultats).toEqual(before.resultats);
  await nav(page,'Mission');await page.getByLabel('Titre de la mission').fill('Brouillon conservé après fermeture');
  await page.getByLabel('Motif / justification').fill('Travail à reprendre');
  await context.close();context=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:true,baseURL:process.env.ATELIER_TEST_URL,viewport:{width:1440,height:1000}});
  page=await context.newPage();await page.goto('/');
  await expect(page.getByLabel('Titre de la mission')).toHaveValue('Brouillon conservé après fermeture');
  expect(errors).toEqual([]);
  fs.writeFileSync(path.join(evidence,'parcours-observe.json'),JSON.stringify({statut:'réussi',navigateur:context.browser()?.version(),fermetureNavigateur:'réussie',repriseBrouillon:'réussie',totaux:after.resultats.totaux,revision:after.dossier_revision},null,2));
 }finally{
  await context.close();
  const target=path.resolve(profile),allowed=path.resolve(os.tmpdir())+path.sep;
  if(!target.startsWith(allowed)||!path.basename(target).startsWith('lnia-browser-'))throw new Error('Profil temporaire hors du répertoire attendu');
  fs.rmSync(target,{recursive:true,force:true});
 }
});

test('Erreur réseau, rejeu identique, conflit, correction et clavier',async({page})=>{
 await create(page,'NOVA · erreurs et reprise');await nav(page,'Lecture');
 await page.locator('#record-picker').selectOption('P04');await page.getByLabel('TTC lu (MAD)').fill('12 34,00');
 await page.getByLabel('Motif / justification').fill('Montant saisi avec mauvais groupement');await page.getByRole('button',{name:'Enregistrer la lecture',exact:true}).click();
 await expect(page.getByRole('alert')).toContainText('Montant invalide');await expect(page.getByLabel('TTC lu (MAD)')).toHaveValue('12 34,00');
 await page.getByLabel('TTC lu (MAD)').fill('970,00');await page.getByLabel('État de lecture').selectOption('relue');
 // La réponse est perdue après une affectation serveur effectivement exécutée (import : clé idempotente).
 await page.getByRole('button',{name:'Enregistrer la lecture',exact:true}).click();await saved(page);
 await nav(page,'Mission');await page.getByLabel('Titre de la mission').fill('Titre saisi avant conflit');await page.getByLabel('Motif / justification').fill('Saisie volontaire à préserver');
 const id=await page.evaluate(()=>JSON.parse(localStorage.getItem('lnia-current')));
 const current=await (await page.request.get('/api/v1/dossiers/'+id)).json();
 await page.request.patch('/api/v1/dossiers/'+id,{data:{expected_revision:current.dossier_revision,acteur:'autre session',motif:'Essai de concurrence',titre:'Titre enregistré par autre session'}});
 await page.getByRole('button',{name:'Enregistrer la mission',exact:true}).click();await expect(page.getByRole('alert')).toContainText('Révision dépassée');
 await expect(page.getByLabel('Titre de la mission')).toHaveValue('Titre saisi avant conflit');
 await page.getByRole('button',{name:'Relire le dossier courant',exact:true}).click();
 await expect(page.getByLabel('Titre de la mission')).toHaveValue('Titre saisi avant conflit');
 await page.getByRole('button',{name:'Reprendre avec la révision courante',exact:true}).click();
 await page.getByRole('button',{name:'Enregistrer la mission',exact:true}).click();await saved(page);
 // Une lecture échouée conserve les champs et leur version attendue.
 await nav(page,'Lecture');await page.getByLabel('Motif / justification').fill('Essai hors connexion');
 await page.route('**/api/v1/dossiers/*/enregistrements/*',route=>route.abort('failed'));
 await page.getByRole('button',{name:'Enregistrer la lecture',exact:true}).click();await expect(page.getByRole('alert')).toBeVisible();
 await expect(page.getByLabel('Motif / justification')).toHaveValue('Essai hors connexion');
 await page.unroute('**/api/v1/dossiers/*/enregistrements/*');await page.getByRole('button',{name:'Réessayer la commande conservée'}).click();await saved(page);
 // Le lien d'évitement et les champs sont accessibles au clavier.
 await page.goto('/');await expect(page.locator('#app')).toHaveAttribute('data-ready','true');await page.keyboard.press('Tab');await expect(page.getByRole('link',{name:'Aller au contenu'})).toBeFocused();
 await page.keyboard.press('Enter');await expect(page.locator('#main')).toBeFocused();
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:path.join(evidence,'mobile.png'),fullPage:true});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
});

test('Réponse import perdue puis rejeu exact sans duplication',async({page})=>{
 await page.goto('/');await page.locator('#actor').fill('Relecteur rejeu');
 await page.getByLabel('Nom du nouveau dossier').fill('NOVA · rejeu import');
 await page.getByRole('button',{name:'Créer un nouveau dossier',exact:true}).click();
 await expect(page.getByRole('heading',{level:1,name:'Sources',exact:true})).toBeVisible();
 await page.route('**/api/v1/dossiers/*/sources',async route=>{await route.fetch();await route.abort('failed');});
 await page.getByRole('button',{name:'Charger le cas NOVA-ATELIER',exact:true}).click();
 await expect(page.getByRole('alert')).toBeVisible();
 const id=await page.evaluate(()=>JSON.parse(localStorage.getItem('lnia-current')));
 const imported=await (await page.request.get('/api/v1/dossiers/'+id)).json();
 expect(imported.dossier_revision).toBe(2);expect(imported.sources).toHaveLength(1);
 await page.unroute('**/api/v1/dossiers/*/sources');await page.reload();
 await page.getByRole('button',{name:'Réessayer la commande conservée'}).click();await saved(page);
 const after=await (await page.request.get('/api/v1/dossiers/'+id)).json();
 expect(after.dossier_revision).toBe(2);expect(after.sources).toHaveLength(1);expect(after.revisions).toHaveLength(9);
});
