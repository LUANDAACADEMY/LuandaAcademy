import os
from flask import Flask, render_template, request, jsonify
import google.generativeai as genai

app = Flask(__name__)

# --- CONFIGURATION DE L'IA ---
# ⚠️ Remarque : Assure-toi que ta clé est correcte et active
import os
# ... au lieu de mettre la clé en dur :
api_key = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=api_key)
# Sélection automatique du modèle Gemini
nom_modele_final = 'gemini-1.5-flash'
try:
    liste_modeles = genai.list_models()
    for m in liste_modeles:
        if 'generateContent' in m.supported_generation_methods:
            nom_modele_final = m.name
            print(f"✅ Modèle sélectionné : {nom_modele_final}")
            break 
except Exception as e:
    print(f"⚠️ Erreur lors du listing des modèles : {e}")

model = genai.GenerativeModel(nom_modele_final)

# --- CONFIGURATION DES CHEMINS ---
DOSSIER_BASE = os.path.dirname(os.path.abspath(__file__))
DOSSIER_IMAGES = os.path.join(DOSSIER_BASE, 'static', 'images')

# --- LOGIQUE DE RECHERCHE LOCALE ---

def trouver_images_pertinentes(question_utilisateur):
    """Cherche des images dont le nom de fichier est dans la question"""
    if not os.path.exists(DOSSIER_IMAGES):
        return []
        
    fichiers = os.listdir(DOSSIER_IMAGES)
    images_trouvees = []
    question_lower = question_utilisateur.lower()
    
    for fichier in fichiers:
        nom_sans_extension = os.path.splitext(fichier)[0].lower()
        # Si le mot clé (ex: "glycolyse") est dans la question de l'utilisateur
        if nom_sans_extension in question_lower and len(nom_sans_extension) > 3:
            images_trouvees.append(fichier)
            
    return images_trouvees

explications_luanda = {
    "glycolyse": {"page": "biochimie", "section": "chapitre1"},
    "cycle de krebs": {"page": "biochimie", "section": "chapitre2"},
    "adn": {"page": "biologie", "section": "genetique"},
}

def chercher_avis_luanda(question_utilisateur):
    question_lower = question_utilisateur.lower()
    for mot_cle, explication in explications_luanda.items():
        if mot_cle in question_lower:
            return explication
    return None

# --- ROUTES DU SITE WEB ---

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/biochimie')
def biochimie():
    return render_template('biochimie.html')

@app.route('/biologie')
def biologie():
    return render_template('biologie.html')

# --- NOUVELLE ROUTE : AUTOMATISATION DE LA BARRE DE RECHERCHE ---
@app.route('/liste_images')
def liste_images():
    """Scanne le dossier images et renvoie la liste pour la barre de recherche JS"""
    try:
        if not os.path.exists(DOSSIER_IMAGES):
            return jsonify([])
            
        fichiers = os.listdir(DOSSIER_IMAGES)
        images = []
        for f in fichiers:
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.svg')):
                # Nettoyage du nom pour l'affichage (ex: "cycle_krebs.png" -> "Cycle krebs")
                titre_propre = f.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ').capitalize()
                images.append({
                    "title": titre_propre,
                    "filename": f
                })
        return jsonify(images)
    except Exception as e:
        print(f"Erreur route liste_images : {e}")
        return jsonify([])

@app.route('/poser_question', methods=['POST'])
def poser_question():
    data = request.json
    question_etudiant = data.get('question', '')

    # 1. Prompt Engineering
    contexte_prof = (
        "Tu es un tuteur expert en chimie, physiologie et biologie pour Luanda Academy. "
        "Réponds de manière structurée avec du Markdown. "
        "Si l'étudiant pose une question sur un processus biologique, explique les étapes clairement. "
        "Question : "
    )
    
    # 2. IA
    try:
        response = model.generate_content(contexte_prof + question_etudiant)
        reponse_ia = response.text
    except Exception as e:
        reponse_ia = f"Désolé, problème de connexion avec l'IA : {str(e)}"

    # 3. Données Locales (Images + Cours Luanda)
    images = trouver_images_pertinentes(question_etudiant)
    avis_luanda = chercher_avis_luanda(question_etudiant)

    return jsonify({
        'reponse': reponse_ia,
        'images': images,
        'avis_luanda': avis_luanda
    })

if __name__ == '__main__':
    # Création automatique du dossier images s'il n'existe pas
    if not os.path.exists(DOSSIER_IMAGES):
        os.makedirs(DOSSIER_IMAGES)
    app.run(debug=True)