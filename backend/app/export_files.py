"""Livrables issus uniquement d'un instantané. Aucun appel IA ni formule source."""
from decimal import Decimal
import hashlib
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import platform
import os
import re
import math
import zipfile
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from app.domain.money import format_mad

ROOT = Path(__file__).resolve().parents[2]
def identity_dir():
    return Path(os.getenv('ATELIER_IDENTITY_DIR', str(ROOT/'frontend/public/identite')))
MAX_XLSX_MINOR = 999_999_999_999_999
SCORES = dict(mission=2, sources=4, anomalies=4, affectations=4, synthese=3, tracabilite=3)
ESSENTIAL = ['fidelite', 'sans_double_compte', 'ecarts_conserves', 'paiements_justifies', 'concordance']
TOTAL_LABELS=dict(ht_minor='HT retenu',tax_minor='TVA retenue',ttc_minor='TTC retenu',paiement_minor='Règlements affectés',
                  reste_minor='Reste à régler',banque_minor='Sorties bancaires',non_affecte_minor='Paiements à rapprocher',
                  en_retard='En retard',echeance_du_jour='Échéance du jour',a_echoir='À échoir',echeance_inconnue='Échéance inconnue')
STATE_LABELS=dict(TOTAL_LABELS,reglee='Réglée',proposee='À relire',relue='Relue',active='Active',a_revoir='À revoir',
                  revoquee='Révoquée',remplacee='Remplacée',incluse='Incluse',exclue='Exclue comme copie',suspendue='Suspendue',
                  ecart_ttc='Écart HT + TVA / TTC',doublon_possible='Copie possible',echeance_non_fournie='Échéance non fournie',montant_absent='Montant absent')
LABELS = dict(mission='Mission et périmètre', sources='Sources et transcription', anomalies='Anomalies',
              affectations='Affectations et totaux', synthese='Synthèse', tracabilite='Traçabilité',
              fidelite='Fidélité aux sources', sans_double_compte='Absence de double compte',
              ecarts_conserves='Écarts sources conservés', paiements_justifies='Paiements justifiés', concordance='Concordance tableau et synthèse')


def dump(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n').encode('utf-8')


def review(snapshot, body):
    values = body.relecture.model_dump()
    score = sum(values[k] for k in SCORES)
    complete = bool(snapshot['donnees']['factures']) and snapshot['resultats']['etat'] != 'brouillon'
    return dict(**values, score=score, maximum=20, relecteur=body.acteur,
                decision='validé' if complete and score>=16 and all(values[k] for k in ESSENTIAL) else 'à reprendre',
                decisions_completes=complete)


def synthesis(s):
    """150–200 mots, détails du lot variables conservés dans le registre et le périmètre."""
    t=s['resultats']['totaux']; b=s['resultats']['ventilation']
    included=[d['rid'] for d in s['decisions'] if d['etat']=='active' and d['contenu']['inclusion']=='incluse']
    ids=', '.join(included) if len(included)<=8 and len(', '.join(included))<=80 else f"{len(included)} pièces, détaillées dans le suivi"
    date=s['dossier']['date_situation']
    detail=[]
    decisions={d['rid']:d['contenu'] for d in s['decisions'] if d['etat']=='active'}
    checks={k['piece_id']:k for k in s['resultats']['controles']}
    for f in s['donnees']['factures']:
        d=decisions.get(f['piece_id'],{});pid=f['piece_id']
        if d.get('inclusion')=='exclue':detail.append(f"{pid} est exclue comme copie de {d['doublon_de']}.")
        if d.get('inclusion')=='suspendue':
            delta=checks[pid]['ecart_minor']
            amount=format_mad(f['ttc_source_minor']) if f['ttc_source_minor'] is not None else 'montant non fourni'
            gap=('+' if delta>=0 else '−')+format_mad(abs(delta)) if delta is not None else 'non calculable'
            detail.append(f"{pid} reste suspendue : {amount} lus, écart {gap}.")
        if d.get('inclusion')=='incluse' and f['echeance'] is None:detail.append(f"{pid} conserve une échéance non fournie.")
    for p in s['donnees']['paiements']:
        available=s['disponibilites']['paiements'][p['mouvement_id']]
        if available and p['date'] is not None and p['date']<=date:
            detail.append(f"{p['mouvement_id']} reste à rapprocher : {format_mad(available)}.")
    explanation=' '.join(detail) if len(detail)<=4 and len(' '.join(detail).split())<=48 else 'Les copies, suspensions, échéances inconnues et paiements à rapprocher sont détaillés par identifiant dans le registre.'
    paragraphs = [
        f"Au {date}, le suivi documentaire en MAD retient {ids or 'aucune pièce confirmée'}. Le TTC retenu atteint {format_mad(t['ttc_minor'])}, les règlements affectés {format_mad(t['paiement_minor'])} et le reste {format_mad(t['reste_minor'])}. Ces montants proviennent des lignes retenues du classeur et des décisions explicites du registre.",
        f"Le reste comprend {format_mad(b['en_retard'])} en retard, {format_mad(b['echeance_du_jour'])} à échéance du jour, {format_mad(b['a_echoir'])} à échoir et {format_mad(b['echeance_inconnue'])} à échéance inconnue. Les sorties bancaires à la date de situation totalisent {format_mad(t['banque_minor'])}, dont {format_mad(t['non_affecte_minor'])} restent à rapprocher. Les mouvements sans correspondance ne réduisent aucun solde.",
        explanation+" Les exclusions ne suppriment aucune source et n’annulent aucune dette. Obtenir les précisions et justificatifs signalés au registre. Responsable : à désigner ; échéance : à fixer. Le relecteur vérifie la concordance des livrables avant transmission. Ce gabarit déterministe ne constitue ni un bilan comptable ni une validation fiscale."
    ]
    count=len(' '.join(paragraphs).split())
    if count>200:
        paragraphs[2]='Les points particuliers et leurs identifiants figurent dans le registre. Responsable : à désigner ; échéance : à fixer. La relecture humaine reste nécessaire avant toute transmission.'
    while len(' '.join(paragraphs).split())<150:
        paragraphs[2]+=' Les données absentes restent signalées sans être inventées ; conserver les sources et documenter chaque correction permet à une autre personne de reprendre le dossier.'
    return paragraphs


def excel_amount(value):
    if value is None:return None
    if abs(value)>MAX_XLSX_MINOR:
        raise ValueError('Montant trop élevé pour un export Excel exact à deux décimales (15 chiffres significatifs)')
    return Decimal(value)/Decimal(100)


def workbook(s, tabs):
    wb=Workbook();wb.remove(wb.active)
    money_fmt='#,##0.00 "MAD";[Red]-#,##0.00 "MAD";0.00 "MAD"'
    for name,headers,data,money_columns in tabs:
        ws=wb.create_sheet(name)
        ws.sheet_view.showGridLines=False;ws.column_dimensions['A'].width=2
        ws.cell(2,2,'LN-IA — '+name).font=Font(name='Calibri',size=14,bold=True,color='173E32')
        for col in range(2,len(headers)+2):ws.cell(2,col).border=Border(bottom=Side(style='thin',color='CBD5C7'))
        ws.cell(3,2,name)
        ws.cell(4,2,f"Situation {s['dossier']['date_situation']} · Révision {s['dossier_revision']} · Instantané {s['export_id']}")
        widths=[21 if i in money_columns else min(48,max(19,max(len(str(row[i] or '')) for row in [headers,*data])+2)) for i in range(len(headers))]
        for ri,row in enumerate([headers,*data],6):
            ws.row_dimensions[ri].height=32 if ri==6 else min(400,max(30,8+13*max(math.ceil(len(str(v or ''))/widths[i])+str(v or '').count('\n') for i,v in enumerate(row))))
            for ci,value in enumerate(row,2):
                cell=ws.cell(ri,ci,value)
                # Forcer tous les textes sources, y compris '=', comme chaînes OOXML.
                if isinstance(value,str):cell.data_type='s'
                cell.font=Font(name='Calibri',size=10,bold=ri==6,color='FFFFFF' if ri==6 else '203630')
                cell.fill=PatternFill('solid',fgColor='173E32' if ri==6 else 'F2F6EF' if ri%2 else 'FFFFFF')
                cell.alignment=Alignment(vertical='center',wrap_text=True,indent=1,horizontal='right' if ci-2 in money_columns and ri>6 else 'left')
                if ri>6 and ci-2 in money_columns:cell.number_format=money_fmt
                ws.column_dimensions[get_column_letter(ci)].width=widths[ci-2]
        ws.freeze_panes='C7';ws.auto_filter.ref=f"B6:{get_column_letter(len(headers)+1)}{max(6,6+len(data))}"
        ws.sheet_properties.pageSetUpPr.fitToPage=True
        ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0;ws.print_title_rows='2:6'
        ws.print_options.horizontalCentered=True
    wb.active=0
    buffer=BytesIO();wb.save(buffer);return buffer.getvalue()


def document_base(s,title):
    doc=Document();section=doc.sections[0]
    section.page_width=Inches(8.5);section.page_height=Inches(11)
    section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
    for name in ['Normal','Title','Heading 1','Heading 2','Header','Footer']:
        style=doc.styles[name];style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
        fonts=style.element.get_or_add_rPr().rFonts
        for attr in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
            fonts.attrib.pop(qn('w:'+attr),None)
        for attr in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+attr),'Times New Roman')
        style.font.size=Pt(18 if name=='Title' else 15 if name.startswith('Heading') else 12)
        style.paragraph_format.space_after=Pt(6);style.paragraph_format.line_spacing=1.1
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
    logo=section.header.paragraphs[0]
    logo.paragraph_format.space_after=Pt(0)
    logo.add_run().add_picture(str(identity_dir()/'logo-LN-IA.png'),width=Inches(1.35))
    doc.add_heading(title,0)
    doc.add_paragraph(f"Situation : {s['dossier']['date_situation']} — Révision : {s['dossier_revision']}")
    doc.add_paragraph(f"Instantané : {s['export_id']}").runs[0].font.size=Pt(9)
    footer=section.footer.paragraphs[0]
    footer.paragraph_format.space_after=Pt(0)
    footer.add_run().add_picture(str(identity_dir()/'prof-el-hisse.png'),width=Inches(.42))
    credit=footer.add_run('  Abderrahman EL HISSE — Auteur de l’atelier · LN-IA')
    credit.font.size=Pt(9)
    doc.core_properties.author='Abderrahman EL HISSE — LN-IA'
    doc.core_properties.subject='Cas pédagogique fictif, gabarit déterministe'
    return doc


def save_doc(doc):
    output=BytesIO();doc.save(output);return output.getvalue()


def table_doc(doc,headers,rows):
    table=doc.add_table(rows=1,cols=len(headers));table.style='Table Grid'
    for cell,value in zip(table.rows[0].cells,headers):cell.text=str(value)
    repeat=OxmlElement('w:tblHeader');table.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        for cell,value in zip(table.add_row().cells,row):cell.text=str(value)
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:run.font.size=Pt(10)
    return table


def build(s):
    c=s['donnees'];t=s['resultats']['totaux'];rev=s['relecture']
    active={d['rid']:d['contenu'] for d in s['decisions'] if d['etat']=='active'}
    included=[f['piece_id'] for f in c['factures'] if active.get(f['piece_id'],{}).get('inclusion')=='incluse']
    excluded=[{**active[f['piece_id']], 'ttc_source_minor':f['ttc_source_minor']} for f in c['factures'] if f['piece_id'] in active and f['piece_id'] not in included]
    lines=synthesis(s);word_count=len(' '.join(lines).split())
    if not 150<=word_count<=200:raise ValueError(f'Synthèse hors longueur : {word_count} mots')
    manifest=dict(export_id=s['export_id'],dossier_id=c['dossier_id'],dossier_revision=s['dossier_revision'],
        date_situation=c['date_situation'],devise='MAD',date_export=s['date_export'],processing_mode='donnees_structurees',
        methode_synthese='gabarit déterministe',mots_synthese=word_count,
        version_regles=s['resultats']['rules_version'],schema_cas=c['schema_version'],schema_base='0002',
        version_prompts='P maître 1.0 ; S 1.0',version_cas='NOVA-ATELIER 1.0 ou lot utilisateur identifié par ses sources',
        python=platform.python_version(),dependances={name:version(name) for name in ['openpyxl','python-docx','fastapi','sqlalchemy','pydantic']},
        code_sha256={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'backend/app').rglob('*.py'))},
        sources_sha256={src['id']:src['sha256'] for src in s['sources']},
        incluses=included,hors_total=excluded,totaux=t,ventilation=s['resultats']['ventilation'],relecture=rev,
        snapshot_sha256=hashlib.sha256(dump(s)).hexdigest(),format_classeur='Instantané de valeurs calculées côté serveur, montants MAD numériques, textes explicites')
    build_info=Path(os.getenv('ATELIER_STATIC_DIR', str(ROOT/'frontend/dist')))/'build-info.json'
    manifest['qualification_frontend']=json.loads(build_info.read_text(encoding='utf-8')) if build_info.exists() else None
    manifest['identite_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(identity_dir().glob('*.png'))}
    manifest['references_production_sha256']={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
        ['pyproject.toml','uv.lock','frontend/package-lock.json','PROMPT-MAITRE-SUIVI-ATELIER-COMPTABLE-LN-IA.md']}
    A=excel_amount
    source_rows=[]
    for source in s['sources']:
        for f in source['contenu']['factures']:
            source_rows.append([f['piece_id'],'Facture',f['source_repere'],f['facture_ref'],f['fournisseur'],f['date_facture'],f['echeance'],A(f['ht_minor']),A(f['tax_minor']),A(f['ttc_source_minor']),source['sha256']])
        for p in source['contenu']['paiements']:
            source_rows.append([p['mouvement_id'],'Paiement',p['source_repere'],p['reference'],p['beneficiaire'],p['date'],None,None,None,A(p['montant_minor']),source['sha256']])
    invoice_headers=['Pièce','Version','Facture','Fournisseur','Date facture','Échéance','HT lu','TVA lue','TTC lu','Lecture','Repère source']
    def invoice_rows(records):return [[f['piece_id'],f['revision'],f['facture_ref'],f['fournisseur'],f['date_facture'],f['echeance'],A(f['ht_minor']),A(f['tax_minor']),A(f['ttc_source_minor']),STATE_LABELS[f['lecture']],f['source_repere']] for f in records]
    payment_headers=['Mouvement','Version','Date','Montant','Référence','Bénéficiaire','Repère source']
    def payment_rows(records):return [[p['mouvement_id'],p['revision'],p['date'],A(p['montant_minor']),p['reference'],p['beneficiaire'],p['source_repere']] for p in records]
    control_rows=[]
    for k in s['resultats']['controles']:
        d=active.get(k['piece_id'],{});f=next(f for f in c['factures'] if f['piece_id']==k['piece_id'])
        control_rows.append([k['piece_id'],A(f['ttc_source_minor']),A(k['ttc_calcule_minor']),A(k['ecart_minor']),', '.join(STATE_LABELS[a] for a in k['anomalies']),STATE_LABELS.get(d.get('inclusion'),'À décider'),d.get('doublon_de'),d.get('motif'),d.get('acteur'),f['source_repere']])
    controls_tab=('Contrôles',['Pièce','TTC lu','TTC calculé','Écart','Anomalies','Décision','Copie de','Motif','Relecteur','Preuve source'],control_rows,{1,2,3})
    v1=[r['contenu'] for r in s['revisions'] if r['revision']==1 and r['type']=='facture']
    p1=[r['contenu'] for r in s['revisions'] if r['revision']==1 and r['type']=='paiement']
    files={}
    files['02-production/extraction-v1.xlsx']=workbook(s,[('Factures V1',invoice_headers,invoice_rows(v1),{6,7,8}),('Paiements V1',payment_headers,payment_rows(p1),{3})])
    files['03-controles/registre.xlsx']=workbook(s,[controls_tab,('Décisions historiques',['Pièce','Version','État','Décision','Motif','Acteur','Date'],[[d['rid'],d['record_revision'],STATE_LABELS[d['etat']],STATE_LABELS[d['contenu']['inclusion']],d['contenu']['motif'],d['contenu']['acteur'],d['date']] for d in s['decisions']],set())])
    files['04-livrables/suivi-final.xlsx']=workbook(s,[
        ('Suivi',['Pièce incluse','TTC retenu','Paiement affecté','Reste','Situation','Jours de retard'],[[r['piece_id'],A(r['ttc_minor']),A(r['paiement_minor']),A(r['reste_minor']),STATE_LABELS[r['situation']],r['jours_retard']] for r in s['resultats']['suivi']],{1,2,3}),
        ('Totaux',['Indicateur','Montant'],[[TOTAL_LABELS[k],A(v)] for k,v in t.items()]+[[TOTAL_LABELS[k],A(v)] for k,v in s['resultats']['ventilation'].items()],{1}),
        ('Sources',['Élément','Type','Repère source','Référence','Fournisseur / bénéficiaire','Date','Échéance','HT','TVA','TTC / mouvement','Empreinte'],source_rows,{7,8,9}),
        ('Extractions',invoice_headers,invoice_rows(c['factures']),{6,7,8}),
        ('Paiements',payment_headers,payment_rows(c['paiements']),{3}),
        ('Affectations',['Mouvement','Version paiement','Pièce','Version facture','Montant','État','Justification','Acteur'],[[a['mouvement_id'],a['paiement_revision'],a['piece_id'],a['facture_revision'],A(a['contenu']['montant_minor']),STATE_LABELS[a['etat']],a['contenu']['justification'],a['contenu']['acteur']] for a in s['affectations']],{4}),controls_tab])
    doc=document_base(s,'Synthèse du suivi documentaire')
    for line in lines:doc.add_paragraph(line)
    doc.add_paragraph(f"Relecture : {rev['relecteur']} — {rev['decision']}. Méthode : gabarit déterministe.").runs[0].font.size=Pt(10)
    files['04-livrables/synthese.docx']=save_doc(doc)
    doc=document_base(s,'Fiche de validation pédagogique')
    doc.add_paragraph(f"Relecteur : {rev['relecteur']} — Score : {rev['score']}/20 — Décision : {rev['decision']}")
    table_doc(doc,['Critère','Points','Maximum'],[[LABELS[k],rev[k],v] for k,v in SCORES.items()])
    doc.add_heading('Contrôles essentiels',1)
    table_doc(doc,['Contrôle','Confirmation'],[[LABELS[k],'Oui' if rev[k] else 'À vérifier'] for k in ESSENTIAL])
    doc.add_paragraph('Toutes les décisions sont renseignées : '+('Oui' if rev['decisions_completes'] else 'Non'))
    doc.add_paragraph('Commentaire : '+(rev['commentaire'] or 'À renseigner par le relecteur.'))
    doc.add_paragraph('Points ouverts : voir le registre et le suivi. Responsable : à désigner. Échéance : à fixer. Une validation pédagogique ne remplace pas une validation comptable ou fiscale.')
    files['05-validation/fiche-validation.docx']=save_doc(doc)
    files['04-livrables/dossier.json']=dump(s)
    files['01-sources/lot-source.json']=dump([src['contenu'] for src in s['sources']])
    files['01-sources/inventaire.json']=dump([dict(element=row[0],type=row[1],repere=row[2],sha256=row[-1]) for row in source_rows])
    files['03-controles/journal.json']=dump(s['audit'])
    files['00-cadrage/mission.md']=(f"# Mission LN-IA\n\n{s['dossier']['titre']}\nSituation : {c['date_situation']} ; MAD ; révision {s['dossier_revision']}.\nSuivi documentaire fictif des factures fournisseurs et règlements.\nConserver sources, valeurs lues, contrôles et décisions. Aucun paiement ni comptabilisation exécuté.\n").encode()
    files['02-production/prompts.md']=('# Consignes réellement utilisées\n\n'+'\n\n'.join(x['contenu']['consigne'] for x in s['traces'])+'\n\nSynthèse : gabarit déterministe export_files.synthesis, version 1.0.\n').encode()
    files['02-production/reponses-v1.md']=('# Propositions initiales\n\nMode : import structuré ou saisie manuelle. Aucun appel IA.\n\n```json\n'+dump([x['contenu'] for x in s['traces']]).decode()+'```\n').encode()
    files['README.md']=(f"# Dossier comptable LN-IA\n\nAbderrahman EL HISSE — LN-IA\n\nSituation {c['date_situation']}, révision {s['dossier_revision']}, instantané {s['export_id']}.\nLire mission, inventaire, V1, registre, suivi, synthèse puis fiche de validation.\n\nPièces incluses : {', '.join(included) or 'aucune'}.\nPièces hors total : {', '.join(x['piece_id'] for x in excluded) or 'aucune décision hors total'}.\nÉtat du dossier : {s['resultats']['etat']}. Validation pédagogique : {rev['decision']} ({rev['score']}/20).\nLes détails et actions sont conservés dans le registre. Responsable à désigner ; échéance à fixer.\n\nCe ZIP pédagogique ne constitue pas une sauvegarde de restauration complète de l'application.\n").encode()
    manifest['fichiers']={path:dict(sha256=hashlib.sha256(data).hexdigest(),octets=len(data)) for path,data in files.items()}
    files['manifest.json']=dump(manifest)
    buffer=BytesIO()
    with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as archive:
        for path,data in files.items():archive.writestr(path,data)
    return buffer.getvalue(),manifest
