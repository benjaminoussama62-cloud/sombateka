# -*- coding: utf-8 -*-
"""Génère le document Word de la stratégie marketing SombaTeka."""
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

NAVY = RGBColor(0x0B, 0x1F, 0x3A)
GOLD = RGBColor(0xC9, 0xA2, 0x27)
GREY = RGBColor(0x55, 0x55, 0x55)

doc = Document()

# Marges
for section in doc.sections:
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)


def h1(text):
    p = doc.add_heading(level=1)
    r = p.add_run(text)
    r.font.color.rgb = NAVY
    r.font.size = Pt(18)
    return p


def h2(text):
    p = doc.add_heading(level=2)
    r = p.add_run(text)
    r.font.color.rgb = GOLD
    r.font.size = Pt(14)
    return p


def h3(text):
    p = doc.add_heading(level=3)
    r = p.add_run(text)
    r.font.color.rgb = NAVY
    r.font.size = Pt(12)
    return p


def para(text, bold=False, italic=False, size=11, color=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    return p


def bullet(text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
    p.add_run(text)
    return p


def quote(text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.8)
    r = p.add_run(text)
    r.italic = True
    r.bold = True
    r.font.size = Pt(12)
    r.font.color.rgb = NAVY
    return p


def table(headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, htxt in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(htxt)
        r.bold = True
        r.font.size = Pt(10)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.rows[ri + 1].cells[ci]
            cell.text = ""
            r = cell.paragraphs[0].add_run(str(val))
            r.font.size = Pt(10)
    doc.add_paragraph()
    return t


# ============ PAGE DE GARDE ============
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(140)
r = p.add_run("SOMBATEKA")
r.font.size = Pt(40)
r.bold = True
r.font.color.rgb = GOLD

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("MARKETPLACE — RÉPUBLIQUE DÉMOCRATIQUE DU CONGO")
r.font.size = Pt(13)
r.font.color.rgb = GREY

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(60)
r = p.add_run("STRATÉGIE D'INGÉNIERIE DU CONSENTEMENT")
r.font.size = Pt(22)
r.bold = True
r.font.color.rgb = NAVY

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Plan marketing fondé sur la psychologie du marché congolais\n(méthode inspirée d'Edward Bernays)")
r.font.size = Pt(12)
r.italic = True

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(200)
r = p.add_run("Document confidentiel — Décembre 2026\nsombatekaonline.com")
r.font.size = Pt(10)
r.font.color.rgb = GREY

doc.add_page_break()

# ============ I. LECTURE DU MARCHÉ ============
h1("I. LA LECTURE FROIDE DU MARCHÉ")

para("SombaTeka est une place de marché : l'application ne vend aucun produit. "
     "Elle met en relation des vendeurs vérifiés et des acheteurs, et fournit "
     "l'infrastructure de confiance qui manque au commerce informel congolais. "
     "Toute la stratégie qui suit découle de cette réalité.", italic=True)

table(
    ["Donnée", "Chiffre", "Conséquence stratégique"],
    [
        ["Population", "~111 M, âge médian 15,8 ans", "Marché jeune, première génération mobile-native"],
        ["Internet", "34 M utilisateurs (30 %)", "Cible réelle = urbain connecté, pas le pays entier"],
        ["Facebook", "87,9 % des réseaux sociaux (~7,4 M)", "Canal n°1, incontournable"],
        ["TikTok", "6,7 M, +51,6 %/an", "Croissance la plus rapide — là où naît la célébrité"],
        ["Instagram / X", "758 K / 264 K", "Marginaux — effort minimal"],
        ["WhatsApp", "Messagerie dominante", "Canal de transaction, pas seulement de chat"],
        ["Mobile Money", "34,3 M comptes (M-Pesa 15,4 M, Airtel 11,1 M, Orange 7,7 M)", "L'infrastructure de paiement existe déjà"],
        ["Diaspora", "2-7 M expatriés, 3,3-4,5 Mds USD/an", "Levier financier + aspirationnel"],
        ["Jumia en RDC", "Absent (retrait Afrique centrale)", "Le terrain est libre, occupé par l'informel"],
    ],
)

para("La conclusion qui change tout : le commerce en ligne existe déjà en RDC — "
     "sur WhatsApp et dans les groupes Facebook, de façon désorganisée, sans "
     "protection, sans réputation. On ne crée pas un marché, on organise un "
     "marché qui existe déjà. La mission de SombaTeka est de devenir "
     "l'infrastructure de confiance de ce commerce.", bold=True)

# ============ II. DIAGNOSTIC PSYCHOLOGIQUE ============
h1("II. LE DIAGNOSTIC PSYCHOLOGIQUE")

para("Bernays ne vendait pas des produits — il vendait des symboles rattachés à "
     "des instincts profonds : liberté, statut, sécurité, appartenance. Quatre "
     "vérités psychologiques structurent le marché congolais :")

h2("1. La peur est l'obstacle n°1 — la confiance est le produit")
para("Les Congolais n'achètent pas en ligne faute de savoir-faire, mais parce "
     "que tout le monde connaît quelqu'un qui s'est fait arnaquer : acompte "
     "envoyé, marchandise fantôme, fausse adresse. Le présentiel rassure : "
     "voir, toucher, marchander, juger la personne en face.")
quote("« SombaTeka ne vend rien. SombaTeka vend la fin de la peur. »")
para("La plateforme n'est pas un magasin : c'est un filtre. Le vendeur vérifié, "
     "l'identité connue, l'historique des transactions — voilà ce qu'on "
     "« vend » réellement à l'acheteur.")

h2("2. « Article 15 » — la débrouille est une fierté nationale")
para("L'identité kinoise repose sur la débrouillardise : le vendeur ambulant, "
     "la maman qui fait commerce sur WhatsApp, le jeune qui « gère ». Vendre "
     "n'est pas honteux — c'est héroïque. Personne ne s'est jamais adressé à "
     "eux comme à des entrepreneurs légitimes.")
quote("« Le vendeur WhatsApp informel ne rejoint pas une plateforme — "
      "il reçoit enfin ses lettres de noblesse. »")

h2("3. La sape et le statut — l'apparence sociale dirige tout")
para("En RDC, l'apparence EST le statut — la sape le prouve depuis 60 ans. "
     "Le badge « Vendeur Vérifié » n'est pas une fonctionnalité : c'est un "
     "vêtement social, quelque chose qu'on exhibe.")
quote("« Le badge vérifié doit être désirable comme un costard de sapeur. »")

h2("4. La confiance passe par les proximités, jamais par les institutions")
para("Le Congolais croit sa famille, son quartier, son église, son musicien "
     "préféré — pas les publicités. C'est le « gouvernement invisible » de "
     "Bernays : la masse suit les leaders d'opinion.")
quote("« On ne touche pas la masse. On touche ceux que la masse écoute. »")

# ============ III. GRAND RÉCIT ============
h1("III. LE GRAND RÉCIT")

quote("« SombaTeka — La fin des arnaques. Le début du commerce digne. »")

para("Deux faces d'une même promesse :")
table(
    ["Côté acheteur", "Côté vendeur"],
    [
        ["Enfin acheter en ligne sans peur", "Enfin vendre en ligne avec honneur"],
        ["Vendeurs vérifiés, identité connue, historique", "Badge, boutique, visibilité nationale, fierté"],
        ["Peur → sécurité", "Débrouille → entrepreneuriat"],
    ],
)

para("Et la couche nationale : « Fait par des Congolais, pour les Congolais » — "
     "Jumia est venu puis a abandonné l'Afrique centrale. Facebook laisse les "
     "arnaqueurs prospérer. SombaTeka est de la maison. Ya mboka.")

h3("Point critique : la fenêtre concurrentielle")
para("Le concurrent le plus sérieux n'est ni Jumia ni Facebook : c'est "
     "CasaKonnect (boutiques vérifiées + argent protégé jusqu'à livraison + "
     "points relais) et LUKATOUT (super-app, ~2 000 boutiques, modèle WhatsApp "
     "+ agents terrain). Tous deux ont compris le même diagnostic de confiance. "
     "La course « Qui devient la place de marché de confiance du Congo » est "
     "ouverte — et le premier à atteindre la masse critique de vendeurs "
     "verrouille le marché par effet de réseau. La fenêtre est maintenant.",
     bold=True)

# ============ IV. LES 8 LEVIERS ============
h1("IV. LES 8 LEVIERS BERNAYS")

h2("Levier 1 — L'arme de la peur, retournée (le plus puissant)")
para("Campagne-documentaire : #JaiPerduMonAcompte. Recueillir les témoignages "
     "réels de Congolais arnaqués en ligne — ils existent par milliers. Format "
     "court TikTok/Facebook : 30 secondes, une personne raconte son arnaque, "
     "chute : « C'est pour ça qu'on a créé SombaTeka — vendeurs vérifiés, "
     "identité connue. »")
para("Méthode « torches de la liberté » : on ne vend pas la plateforme, on "
     "vend la libération d'une douleur collective.", italic=True)

h2("Levier 2 — La noblesse du vendeur : « Commerçant Certifié SombaTeka »")
para("Le KYC est présenté comme une distinction, pas une formalité. Le badge "
     "devient :")
bullet("un autocollant vitrine « Commerçant Vérifié SombaTeka » — comme Visa "
       "ou M-Pesa sur les devantures ;")
bullet("une carte digitale partageable sur le statut WhatsApp ;")
bullet("un grade : Vendeur → Vendeur Pro → Boutique Certifiée.")

h2("Levier 3 — Le gouvernement invisible : pasteurs, musiciens, mamans-leaders")
para("Hiérarchie de la confiance en RDC :")
bullet("Les églises de réveil : autorité morale massive (ex. Nadège Impote, "
       "1,8 M abonnés). Présenter SombaTeka comme l'outil anti-arnaque qui "
       "protège la communauté.", "1. ")
bullet("La musique : le challenge TikTok est LE moteur culturel congolais. "
       "Viser les créateurs « quartier » (50-500 K abonnés), plus crédibles et "
       "abordables que les stars. #SombaChallenge : « montre ce que tu vends ».",
       "2. ")
bullet("Les mamans vendeuses : cible prioritaire absolue — les acheteurs en "
       "ligne sont majoritairement des femmes de 18-34 ans (étude Target). "
       "Recruter les vendeuses WhatsApp influentes des groupes de mamans.",
       "3. ")

h2("Levier 4 — Les agents de terrain : le présentiel DE l'app")
para("Les gens veulent du présentiel : donnons-leur. Des « Agents SombaTeka » "
     "déployés dans les marchés physiques — Marché Central, Gambela, Zando, "
     "Marché de la Liberté. Ils inscrivent les vendeurs sur place, prennent "
     "les photos pour eux, publient leurs premières annonces. Commission par "
     "vendeur activé. La rue recrute la rue.")

h2("Levier 5 — La preuve sociale publique et permanente")
para("Rendre le commerce SombaTeka visible :")
bullet("Compteur public en page d'accueil : « X vendeurs · Y annonces · Kinshasa » ;")
bullet("« Vendu en 2 jours » affiché sur les annonces vendues ;")
bullet("Témoignages vidéo UGC : le premier vendeur qui écoule un frigo via "
       "l'app = vidéo d'1 minute repartagée partout ;")
bullet("Chaque vendeur vérifié exhibe son badge = des centaines de micro-"
       "panneaux publicitaires.")

h2("Levier 6 — La diaspora : le coffre et le miroir")
para("3,3 milliards USD/an envoyés par la diaspora. Deux usages :")
bullet("« Achète pour ta famille, livré à Kinshasa » : le membre de la "
       "diaspora paie depuis l'Europe, la famille reçoit le produit à Kin — "
       "capter les transferts au moment de leur usage ;")
bullet("L'aspiration : ce que la diaspora utilise est perçu comme moderne. "
       "Contenu tourné à Paris/Bruxelles : « les Congolais de l'étranger "
       "vendent aussi sur SombaTeka ».")

h2("Levier 7 — Le rituel du marchandage, préservé")
para("Le marchandage n'est pas un bug, c'est un rituel social. Ne jamais tuer "
     "la négociation — la mettre en avant dans la messagerie : « Discute le "
     "prix comme au marché, mais cette fois le vendeur est vérifié. »")
quote("« Le même marché. Sans les arnaques. »")

h2("Levier 8 — Les 500 Vendeurs Fondateurs : la rareté fondatrice")
para("Les 500 premiers commerçants certifiés reçoivent :")
bullet("badge « Fondateur » permanent ;")
bullet("mise en avant gratuite pendant 6 mois ;")
bullet("formation photo/marketing gratuite ;")
bullet("accès au groupe WhatsApp direct avec l'équipe.")
para("Rareté + statut + réciprocité : on donne d'abord, ils rendent ensuite en "
     "loyauté et en bouche-à-oreille. C'est ainsi que naissent les "
     "évangélistes.", italic=True)

# ============ V. PLAN D'EXÉCUTION ============
h1("V. LE PLAN D'EXÉCUTION SÉQUENCÉ")

h2("Phase 0 — Le stock (semaines 1-3, avant TOUTE publicité)")
para("Une place de marché vide est une tombe. Avant le moindre marketing :")
bullet("300+ annonces réelles seedées à Kinshasa (téléphones, mode, "
       "électroménager, véhicules) ;")
bullet("50+ vendeurs vérifiés, recrutés par agents de terrain ;")
bullet("10 témoignages vidéo de vendeurs/acheteurs tournés ;")
bullet("WhatsApp Business + numéro support visible partout — la confiance, "
       "c'est un humain joignable.")

h2("Phase 1 — Lancement Kinshasa (mois 1-2)")
bullet("Campagne #JaiPerduMonAcompte (témoignages arnaques → solution) ;")
bullet("5-10 micro-influenceurs TikTok/Facebook kinois (50-500 K abonnés) ;")
bullet("Agents dans 2-3 marchés physiques ;")
bullet("Radio : spots Top Congo / Radio Okapi — LE média de masse crédible ;")
bullet("Facebook Ads ciblés Kinshasa, 18-40 ans, petits budgets récurrents.")

h2("Phase 2 — La preuve (mois 2-4)")
bullet("UGC massif : chaque vente réussie = vidéo repartagée ;")
bullet("Compteurs publics croissants ;")
bullet("« Vendeur de la semaine » — rituel récurrent, lot de visibilité ;")
bullet("Premier partenariat église / association de mamans.")

h2("Phase 3 — Expansion (mois 4+)")
bullet("Lubumbashi (2e marché, acheteurs en ligne déjà actifs), puis Goma ;")
bullet("Lancement diaspora (Belgique/France) : « achetez pour les vôtres » ;")
bullet("Mobile Money intégré (M-Pesa 15,4 M actifs) — l'escrow, quand il "
       "arrive, est le kill feature contre les arnaques.")

# ============ VI. MESSAGES CLÉS ============
h1("VI. LES MESSAGES CLÉS")

table(
    ["Audience", "Message"],
    [
        ["Acheteur", "« Avant, tu envoyais un acompte et tu priais. Maintenant, le vendeur est vérifié. »"],
        ["Vendeuse WhatsApp", "« Ton commerce mérite mieux qu'un groupe qui disparaît. Ta boutique, ton nom, tes clients. »"],
        ["Jeune débrouillard", "« L'Article 15 a changé d'époque. SombaTeka, c'est la débrouille version 2026. »"],
        ["Marché / terrain", "« Le même marché. Sans les arnaques. »"],
        ["Diaspora", "« Pour ta famille à Kin — tu paies ici, c'est livré là-bas. »"],
        ["National", "« Jumia est parti. Facebook vend du vent. SombaTeka est Congolais. »"],
    ],
)

# ============ VII. MÉTRIQUES ============
h1("VII. LES MÉTRIQUES QUI COMPTENT")
para("Pas les vanity metrics — la santé réelle de la place de marché :")
bullet("Annonces actives à Kinshasa (le stock — métrique vitale) ;", "1. ")
bullet("% de vendeurs avec ≥ 1 vente/semaine (la vraie utilité) ;", "2. ")
bullet("Temps médian de la première vente d'un nouveau vendeur (activation) ;", "3. ")
bullet("Part des conversations via messagerie in-app (engagement) ;", "4. ")
bullet("Signalements d'arnaque traités < 24 h (la confiance se mesure) ;", "5. ")
bullet("Coût d'acquisition par vendeur actif (via agents terrain).", "6. ")

# ============ VIII. PIÈGES ============
h1("VIII. LES 4 PIÈGES MORTELS")
bullet("Publier avant d'avoir du stock — une app vide = preuve que « ça ne "
       "marche pas », verdict définitif ;", "1. ")
bullet("Viser tout le pays d'emblée — Kinshasa d'abord : densité = livraison "
       "possible = transactions réelles ;", "2. ")
bullet("Vendre « la technologie » — personne n'achète une app ; vendre la "
       "sécurité, l'honneur, la débrouille réussie ;", "3. ")
bullet("Ignorer WhatsApp — on ne remplace pas WhatsApp, on s'en sert : chaque "
       "annonce partageable en statut = publicité virale gratuite.", "4. ")

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("La formule Bernays en une phrase :")
r.bold = True
r.font.size = Pt(12)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("On ne dit pas aux Congolais d'acheter en ligne — on fait en sorte "
              "que ce soit le vendeur vérifié et l'acheteur protégé qui "
              "définissent ce qu'est un Congolais moderne.")
r.italic = True
r.bold = True
r.font.size = Pt(13)
r.font.color.rgb = NAVY

doc.save(r"C:\Users\ADMIN\Downloads\SombaTeka-Strategie-Marketing-RDC.docx")
print("OK")
