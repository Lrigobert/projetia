import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from google import genai

# --- Configuration Gemini ---
# La clé API est lue depuis les secrets GitHub
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# --- Configuration Email ---
SENDER_EMAIL = os.environ.get("MAIL_SENDER_ADDRESS")
SENDER_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")  # Le Mot de Passe d'Application
RECEIVER_EMAIL = os.environ.get("COMMITER_EMAIL")

def generate_email_content(code_diff):
    """Appelle Gemini pour analyser le code et générer le contenu de l'e-mail."""
    if not GEMINI_API_KEY:
        return "Erreur: La clé API Gemini n'est pas configurée."
    
    # 1. Configuration de l'API
    client = genai.Client(api_key=GEMINI_API_KEY)

    # 2. Le Prompt pour Gemini
    prompt = f"""
    En tant qu'expert en revue de code et en sécurité, analyse ce diff de code GitHub. 
    Tu dois fournir une analyse critique du code.

    Format de réponse attendu :
    1. Un titre concis.
    2. Un résumé de l'analyse (maximum 50 mots).
    3. Une liste des points positifs et des bonnes pratiques.
    4. Une liste des erreurs, bugs potentiels ou failles de sécurité, classées par sévérité.
    5. Un court message de clôture encourageant.
    6. Le tout doit être formaté en **HTML simple et esthétique** (utilise des `<h3>`, des listes `<ul>` et des couleurs de base pour la sévérité).

    DIFF DE CODE À ANALYSER :
    ---
    {code_diff}
    ---
    """
    
    # 3. Appel de l'API Gemini
    print("Appel de l'API Gemini pour l'analyse...")
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',  # Un modèle rapide et efficace pour cette tâche
            contents=prompt,
        )
        return response.text
    except Exception as e:
        print(f"Erreur lors de l'appel à l'API Gemini: {e}")
        return f"<h1>Erreur d'Analyse</h1><p>Impossible d'analyser le code. Erreur Gemini: {e}</p>"


def send_review_email(subject, html_body):
    """Envoie l'e-mail via le serveur SMTP de Gmail."""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = SENDER_EMAIL
        msg['To'] = RECEIVER_EMAIL

        # Attache le contenu HTML
        part1 = MIMEText(html_body, 'html')
        msg.attach(part1)

        # Connexion au serveur SMTP de Gmail
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.ehlo()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, msg.as_string())
        server.close()
        print(f"E-mail de revue de code envoyé à : {RECEIVER_EMAIL}")
    except Exception as e:
        print(f"Erreur lors de l'envoi de l'e-mail : {e}")
        print("Vérifiez que le 'Mot de passe d'application' est correct.")

if __name__ == "__main__":
    # Récupère le diff généré par le workflow
    DIFF_FILE = "code_diff.txt"
    if not os.path.exists(DIFF_FILE):
        print(f"Erreur: Le fichier de différence '{DIFF_FILE}' est manquant.")
        # Envoyer un e-mail d'échec simple si possible
        exit(1)
        
    with open(DIFF_FILE, 'r') as f:
        diff_content = f.read()

    if not diff_content.strip():
        print("Pas de modifications à analyser.")
        exit(0)

    # 1. Analyse par Gemini (génération du HTML)
    html_review = generate_email_content(diff_content)
    
    # 2. Envoi de l'e-mail
    repo_name = os.environ.get("GITHUB_REPOSITORY")
    commit_sha = os.environ.get("GITHUB_SHA")[:7] # Les 7 premiers caractères du SHA
    subject = f"Code Review Gemini: Changement dans {repo_name} ({commit_sha})"
    
    send_review_email(subject, html_review)
