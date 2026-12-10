"""Supports M1 séparés, prompts S repris sans modification et sources sans corrigé."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.export_files import document_base, table_doc, save_doc
from app.domain.money import format_mad
from docx.shared import Pt, Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT=ROOT/'supports/M1'
SOURCE=ROOT/'docs/sources/guide-comptable-ln-in.txt'
CASE=json.loads((ROOT/'fixtures/nova-atelier.json').read_text(encoding='utf-8'))
STEPS=[('00–15','15','Cadrage','Mission, date, devise, livrables et rôles'),
       ('15–35','20','Préparation','Nouveau dossier, inventaire et sources A/B/C'),
       ('35–65','30','Extraction','P1, V1 conservée et lecture comparée'),
       ('65–75','10','Pause','Enregistrer la lecture avant la pause'),
       ('75–110','35','Contrôle','P2, registre et décisions motivées'),
       ('110–135','25','Suivi','P3, affectations, totaux et échéances'),
       ('135–160','25','Synthèse','P4, 150 à 200 mots et actions'),
       ('160–180','20','Remise','P5, relecture croisée, grille et export')]
GRID=[('Mission et périmètre','2','Date, devise, livrables et responsabilités explicites'),
      ('Sources et transcription','4','Toutes les lignes et leurs repères, valeurs fidèles'),
      ('Anomalies et décisions','4','Constats prouvés, décisions motivées, écarts conservés'),
      ('Affectations et totaux','4','Rapprochements justifiés et égalités reproductibles'),
      ('Synthèse','3','150 à 200 mots, même périmètre et actions précises'),
      ('Traçabilité et reprise','3','V1, corrections, prompts, réponses et versions retrouvables')]


def prompts():
    text=SOURCE.read_text(encoding='utf-8')
    labels=[('P1','Extraction','Contrôle de sortie'),('P2','Registre de contrôle','Exemples de décisions à justifier'),
            ('P3','Tableau de suivi','Vérification dans le tableur'),('P4','Synthèse de suivi','Relire avant de remettre'),
            ('P5','Relecture par une autre personne','Adapter au public')]
    return [(pid,title,text.split(f'Prompt {pid}. {title}\n',1)[1].split('\n'+end,1)[0].strip()) for pid,title,end in labels]


def base(title):
    doc=document_base({'dossier':{'date_situation':'2026-12-09'},'dossier_revision':'M1 v1.0',
                       'export_id':'Support de séance, 10 décembre 2026'},title)
    footer=doc.sections[0].footer.paragraphs[0]
    footer.add_run('   Page ')
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    for p in doc.paragraphs:
        for r in p.runs:
            if r.font.size==Pt(9):r.font.size=Pt(9)
    return doc


def table(doc,headers,rows):
    table_doc(doc,headers,rows)
    target=doc.tables[-1]
    widths=None
    if headers[0]=='Minutes':widths=[.7,.65,1.0,4.15]
    elif headers[0]=='Critère':widths=[2.0,.85,3.65]
    elif len(headers)==2:widths=[2.0,4.5]
    if widths:
        target.autofit=False
        for col,width in zip(target.columns,widths):col.width=Inches(width)
        for row in target.rows:
            for cell,width in zip(row.cells,widths):cell.width=Inches(width)


def para(doc,text):doc.add_paragraph(text)
def heading(doc,text):doc.add_heading(text,1)
def page(doc,title):doc.add_page_break();heading(doc,title)
def bullets(doc,items):
    for item in items:doc.add_paragraph(item,style='List Bullet')
def prompt(doc,item):
    pid,title,text=item;doc.add_heading(f'{pid}. {title}',2)
    for p in text.splitlines():para(doc,p)


def participant(p):
    doc=base('M1 — Premier dossier')
    para(doc,'Version participant. Produire un suivi fournisseurs que le relecteur peut reprendre depuis les sources. Cas fictif NOVA-ATELIER, situation au 9 décembre 2026, montants en MAD.')
    heading(doc,'Préparer votre travail')
    para(doc,'Prérequis : savoir lire une facture et un extrait bancaire, utiliser un navigateur et ouvrir des fichiers Excel et Word. La copie locale est préparée par le formateur. Aucun compte IA ni accès réseau n’est requis.')
    para(doc,'En binôme, désignez un producteur et un relecteur. Renseignez votre nom dans l’interface. Créez un nouveau dossier, puis chargez le cas NOVA-ATELIER depuis Sources. Le chargement ne confirme aucune décision.')
    table(doc,['Minutes','Durée','Étape','Production'],STEPS)
    heading(doc,'Votre fiche mission')
    table(doc,['Champ','À compléter'],[(x,'________________________________') for x in ['Binôme et rôles','Besoin et limites','Sources et outils autorisés','Date et emplacement de remise']])
    page(doc,'Sources A et B — Six pièces à conserver')
    para(doc,'Chaque pièce associe la ligne A (identité et dates) et la ligne B (montants). Repère : guide S, section 03, tableaux A et B, pièce Pxx. « Non fournie » reste une absence, jamais une date inventée.')
    table(doc,['Pièce','Référence','Fournisseur','Facture','Échéance'],[
        (f['piece_id'],f['facture_ref'],f['fournisseur'],f['valeurs_sources']['date_facture'],f['valeurs_sources']['echeance']) for f in CASE['factures']])
    table(doc,['Pièce','HT lu (MAD)','TVA lue (MAD)','TTC lu (MAD)'],[
        (f['piece_id'],f['valeurs_sources']['ht_lu'],f['valeurs_sources']['tva_lue'],f['valeurs_sources']['ttc_lu']) for f in CASE['factures']])
    heading(doc,'Source C — Trois sorties bancaires')
    table(doc,['Mvt','Date','MAD','Référence','Bénéficiaire'],[
        (f['mouvement_id'],f['date'],f['montant_source'],f['reference'],f['beneficiaire']) for f in CASE['paiements']])
    para(doc,'Repère : S, section 04, tableau C, mouvement Bxx. Les montants de TVA sont fournis ; l’exercice contrôle l’addition sans déterminer un taux ni un régime fiscal.')
    page(doc,'Extraction et contrôle — P1 et P2')
    para(doc,'Textes du guide S, sections 05 et 06, repris sans modification. Au palier A, appliquez ces consignes manuellement dans Sources, Lecture et Contrôles ; les calculs sont déterministes. Aucun appel IA n’est simulé. Si un outil autorisé est utilisé hors application, conserver sa réponse réelle et son contexte, après relecture.')
    prompt(doc,p[0]);prompt(doc,p[1])
    para(doc,'Dans Lecture, comparez chaque champ à sa source, corrigez avec un motif puis marquez la lecture relue. Dans Contrôles, consignez la décision et la preuve. Gardez la V1 : ne remplacez jamais silencieusement une valeur source par un calcul.')
    page(doc,'Tableaux de travail et dictionnaire')
    para(doc,'À compléter dans l’interface ou sur cette fiche de continuité. Reprendre ensuite la saisie dans l’application avec les mêmes repères et motifs.')
    table(doc,['Champ','Signification'],[
        ('piece_id / mouvement_id','Identifiant stable de la pièce ou du mouvement'),
        ('source_repere / valeurs_sources','Origine retrouvable et transcription littérale'),
        ('ht_lu / tva_lue / ttc_lu','Montants lus ; calcul séparé de la source'),
        ('ttc_calcule / ecart','HT + TVA ; TTC lu moins TTC calculé'),
        ('lecture / revision','État de relecture ; version conservée après correction'),
        ('inclusion / motif / relecteur','Décision explicite, justification et auteur déclaré'),
        ('paiement_affecte / reste','Paiements justifiés ; TTC retenu moins affectations'),
        ('situation','Réglée, retard, jour, à échoir ou échéance inconnue')])
    table(doc,['Pièce','Constat et preuve','Décision et motif'],[(f['piece_id'],'________________','________________') for f in CASE['factures']])
    table(doc,['Mvt','Pièce retenue ou non affecté','Justification'],[(f['mouvement_id'],'________________','________________') for f in CASE['paiements']])
    para(doc,'Trace de chaque essai : consigne exacte, date, contexte joint, mode réellement utilisé, résultat V1, correction et motif, relecteur. Gardez les réponses effectivement obtenues ; ne créez aucune trace d’appel IA fictif.')
    page(doc,'Suivi et synthèse — P3 et P4')
    para(doc,'Textes du guide S, sections 07 et 08. Ces consignes guidées indiquent le périmètre à justifier ; les décisions restent à confirmer par le relecteur.')
    prompt(doc,p[2]);prompt(doc,p[3])
    para(doc,'Dans Règlements, choisissez explicitement la facture, le montant et le motif. Vérifiez les disponibilités. Dossier final présente les totaux et une synthèse calculée : relisez le texte et confrontez-le à votre production personnelle de 150 à 200 mots.')
    page(doc,'Relecture et remise — P5')
    prompt(doc,p[4])
    table(doc,['Critère','Maximum','Attendu'],GRID)
    para(doc,'Seuil proposé : 16/20 et tous les contrôles essentiels satisfaits. Confirmer la fidélité, l’absence de double compte, la conservation de l’écart P04, B03 non affecté et la concordance tableau-synthèse. Sinon : à reprendre, avec correction attendue. Un point du scénario peut rester ouvert s’il est correctement documenté.')
    bullets(doc,['Enregistrer ou effacer vos brouillons avant export ; indiquer relecteur, motif et commentaire utile.',
                 'Remettre le ZIP de Dossier final : sources, V1, registre, suivi XLSX, synthèse DOCX, JSON, fiche de validation et manifeste. Joindre votre synthèse personnelle si elle diffère du gabarit.',
                 'Conserver le ZIP téléchargé et vérifier son ouverture. Ce ZIP est une remise pédagogique ; demander au formateur une sauvegarde complète pour reprendre la base.'])
    para(doc,'Temps observés : préparation ____ min ; production ____ min ; relecture ____ min. Corrections de lecture ____ ; points encore ouverts ____. Responsable des actions : à désigner si absent ; échéance : à fixer si absente.')
    para(doc,'En cas de panne : utiliser la page de travail et les sources jointes, conserver tous les motifs, puis reprendre la saisie. Ne transmettre que des données fictives ou autorisées.')
    (OUT/'participant/M1-participant.docx').write_bytes(save_doc(doc))


def trainer():
    doc=base('M1 — Conduite du formateur')
    para(doc,'Document formateur. Ne pas distribuer le corrigé avant la première production. Objectif : faire expliquer chaque valeur, calcul et décision d’un suivi fournisseurs reproductible en 180 minutes.')
    heading(doc,'Avant l’arrivée du groupe')
    bullets(doc,['Exécuter diagnostiquer.ps1 ; démarrer la copie préparée ; créer un dossier de démonstration distinct. Préparer un dossier neuf par binôme sur son poste local.',
                 'Distribuer uniquement M1-participant.docx, sources-nova-atelier.json, prompts-P1-P5.md et la grille vierge. Garder ce document et le corrigé hors des copies participant.',
                 'Vérifier Excel/Word ou un lecteur compatible et l’emplacement de remise. Aucun service IA ni OCR n’est requis au palier A. Aucune donnée client réelle.',
                 'Préparer la fiche de continuité imprimée ; tester la sauvegarde et la restauration dans un dossier neuf avant la séance.'])
    table(doc,['Minutes','Durée','Étape','Conduite'],STEPS)
    para(doc,'Démonstration : charger le lot sans décisions ; retrouver une source et sa V1 ; corriger un champ avec motif ; distinguer la lecture relue de la décision d’inclusion. Montrer une affectation justifiée, puis une pièce hors total conservée. Ne pas remplir les décisions du dossier participant à sa place.')
    page(doc,'Corrigé et égalités de contrôle')
    para(doc,'Référence : guide S, sections 06 à 09. Six pièces et trois mouvements restent accessibles. Le périmètre retenu comprend P01, P02, P05 et P06.')
    table(doc,['Pièce','TTC MAD','Affecté MAD','Reste MAD','Situation'],[
        ('P01','1 440,00','1 440,00','0,00','Réglée'),('P02','3 000,00','2 000,00','1 000,00','Retard de 4 jours'),
        ('P05','1 800,00','0,00','1 800,00','Échéance inconnue'),('P06','720,00','0,00','720,00','À échoir le 15/12'),
        ('Total','6 960,00','3 440,00','3 520,00','Quatre pièces')])
    bullets(doc,['P03 : copie de P02, source conservée et contribution exclue, lien vers P02 avec justification.',
                 'P04 : TTC source 970,00 ; HT 800,00 + TVA 160,00 = 960,00 ; écart +10,00 MAD. Garder 970,00 comme lecture et suspendre l’inclusion. Ne pas annuler une dette.',
                 'P05 : conserver les montants contrôlés, aucune échéance inventée ; demander la date, responsable à désigner et échéance d’action à fixer.',
                 'B01 vers P01 : 1 440,00 ; B02 vers P02 : 2 000,00 ; B03 : 400,00 sans affectation, faute de preuve concordante.'])
    table(doc,['Égalité','MAD'],[
        ('HT retenu + TVA retenue = TTC','5 800,00 + 1 160,00 = 6 960,00'),
        ('TTC − affectations = reste','6 960,00 − 3 440,00 = 3 520,00'),
        ('Retard + jour + à échoir + inconnue','1 000,00 + 0,00 + 720,00 + 1 800,00 = 3 520,00'),
        ('Affecté + non affecté = banque','3 440,00 + 400,00 = 3 840,00')])
    para(doc,'Erreurs attendues : fusion de P02/P03 à l’extraction, correction silencieuse de P04, échéance fictive de P05, déduction de B03 du reste, confusion entre TTC source et TTC retenu. Faire revenir à la pièce, au calcul et au motif ; conserver la première version.')
    para(doc,'Après la séance, réaliser la sauvegarde complète et conserver son manifeste avec la copie du code qualifiée. Le kit local reste lié à son poste préparé : ne pas déplacer la .venv en espérant une installation portable.')
    page(doc,'Évaluer, transmettre et assurer la continuité')
    table(doc,['Critère','Maximum','Éléments observables'],GRID)
    para(doc,'Noter chaque critère de 0 au maximum selon les preuves réellement présentes. Proposer « validé » à partir de 16/20 seulement si les cinq contrôles essentiels sont satisfaits : valeurs fidèles, pas de double compte, écart P04 conservé, B03 non affecté et concordance suivi-synthèse. Sinon documenter une reprise ciblée. Le score ne vaut pas validation comptable ou fiscale.')
    heading(doc,'Prompts et traces')
    para(doc,'P1 à P5 sont repris intégralement du guide S dans le fichier commun prompts-P1-P5.md et le support participant. Source figée et empreinte dans provenance.json. Au palier A, les consignes guident le travail humain ; la synthèse affichée est un gabarit déterministe. Conserver une production personnelle distincte si demandée. Un service externe autorisé exige ses consignes et réponses réelles, pas une preuve inventée.')
    heading(doc,'Panne ou retard du groupe')
    para(doc,'Sans navigateur : continuer sur les tableaux de travail et les sources imprimées. Sans Excel/Word : conserver le ZIP et relire les tableaux dans l’interface. Après incident : restaurer la dernière sauvegarde vers un répertoire neuf, contrôler les neuf sources et les versions puis démarrer avec -Reprise. Les brouillons navigateur non enregistrés ne sont pas dans SQLite ; les faire enregistrer avant la sauvegarde.')
    heading(doc,'Remise et bilan')
    para(doc,'Faire ouvrir le ZIP par le relecteur ; comparer ses chiffres à ceux du dossier. Relever les temps de préparation, production et relecture séparément, le nombre de corrections et les points ouverts. Une personne absente doit pouvoir retrouver chaque montant et décision. Aucun gain de temps n’est annoncé sans mesure.')
    (OUT/'formateur/M1-formateur.docx').write_bytes(save_doc(doc))


def grid():
    doc=base('M1 — Fiche de validation')
    para(doc,'Binôme : __________________  Relecteur : __________________')
    para(doc,'Dossier et révision : __________________  Date de contrôle : __________')
    table(doc,['Critère','Maximum','Score et preuve'],[(r[0],r[1],'________________') for r in GRID])
    heading(doc,'Contrôles essentiels')
    table(doc,['Vérification','Oui / Non et preuve'],[(r,'________________') for r in [
        'Fidélité des valeurs sources','Absence de double compte','Écart P04 conservé','B03 conservé sans affectation','Concordance tableau et synthèse']])
    para(doc,'Total : ____ /20. Décision : validé / à reprendre. Seuil proposé : 16/20 et cinq contrôles satisfaits. Motif : __________________________________________')
    para(doc,'Corrections et points ouverts : ____________________________________')
    para(doc,'Action : __________________ Responsable : __________________ Échéance : __________')
    signature=doc.add_paragraph('Signature de relecture : __________________  Date : __________')
    signature.paragraph_format.space_before=Pt(43.2)
    para(doc,'Cette validation pédagogique ne remplace pas une validation comptable ou fiscale.')
    for folder in ['participant','formateur']:(OUT/folder/'M1-grille-validation.docx').write_bytes(save_doc(doc))


def main():
    for folder in ['participant','formateur']:(OUT/folder).mkdir(parents=True,exist_ok=True)
    p=prompts();participant(p);trainer();grid()
    text='# M1 — Prompts P1 à P5\n\nReprise intégrale du guide S, sections 05 à 08 et 11. Au palier A, consignes de travail manuel ; aucun appel IA automatique.\n\n'
    text+='\n\n'.join(f'## {pid}. {title}\n\n{body}' for pid,title,body in p)
    for folder in ['participant','formateur']:
        (OUT/folder/'prompts-P1-P5.md').write_text(text+'\n',encoding='utf-8')
        shutil.copyfile(ROOT/'fixtures/nova-atelier.json',OUT/folder/'sources-nova-atelier.json')
        provenance={'guide':'S, guide-comptable-ln-in.docx','guide_sha256':hashlib.sha256((ROOT/'docs/sources/guide-comptable-ln-in.docx').read_bytes()).hexdigest(),
            'extraction_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'prompts':'P1-P5 intégraux, sans reformulation',
            'cas':'NOVA-ATELIER 1.0','support':'M1 1.0','duree_minutes':180,'date_situation':'2026-12-09','mode':'donnees_structurees'}
        (OUT/folder/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
        with zipfile.ZipFile(OUT/f'M1-{folder}.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted((OUT/folder).iterdir()):archive.write(path,path.name)
    print('Supports M1 produits dans',OUT)


if __name__=='__main__':main()
