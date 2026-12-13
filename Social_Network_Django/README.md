# Social_Network_Django - Emotion Detection in Online Social Networks

Django social network with three integrated, **pre-trained** models (nothing is trained inside Django):

* **Multi-label emotion detection** on each post (several emotions + scores, using the saved per-label thresholds).
* **Comment sentiment** (Positive / Negative / Neutral) with a Chart.js bar chart under every post.
* **Cyberbullying detection** on each post - an *advisory* flag for administrator review. Flagged posts are never deleted automatically.

## 1. Setup (Windows PowerShell; macOS/Linux use `source .venv/bin/activate`)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
```
Use the **same scikit-learn version** that trained the models (printed in the notebook and stored in each `metadata.json`).

## 2. Add the trained models
Run `Social_Network_AI_Model_Training.ipynb`, then copy its three folders into `ml_artifacts/`:
```
ml_artifacts/emotion/        model.joblib vectorizer.joblib labels.json thresholds.json metadata.json
ml_artifacts/sentiment/      model.joblib vectorizer.joblib labels.json metadata.json
ml_artifacts/cyberbullying/  model.joblib vectorizer.joblib labels.json threshold.json metadata.json
```
Then record them in the ML_Models table (name, file path, test F1):
```powershell
python manage.py register_models
```
Without the artifacts the site still runs, but **posting and commenting are refused with a clear message** (no fabricated predictions). The admin dashboard shows which models are loaded.
`ai_services/predict.py` is the same file as the notebook's `inference/predict.py`; keep them identical.

## 3. Create the administrator (no password in source code)
```powershell
python manage.py create_admin          # prompts securely
# or non-interactively, e.g. for a demo:
$env:DJANGO_ADMIN_USERNAME="admin"; $env:DJANGO_ADMIN_EMAIL="admin@example.com"; $env:DJANGO_ADMIN_PASSWORD="<choose-a-strong-password>"
python manage.py create_admin
```
Sign in at <http://127.0.0.1:8000/manage/login/>. Publish demo credentials in your own report, never in the code.

## 4. Run
```powershell
python manage.py runserver
```
Open <http://127.0.0.1:8000/>. Bootstrap, icons and Chart.js load from a CDN, so the browser needs internet access.

## 5. Tests
```powershell
python manage.py test
```
57 tests cover registration/login, profiles, friend requests (send / accept / reject / list), posts, feed visibility, emotions, comments, sentiment chart counts, reactions, cyberbullying flagging, admin monitoring and deletion, activation/deactivation and access control.
They use tiny **stub** models built on the fly by `ai_services/testing.py` (test code only, never loaded at runtime), so you can run them before the real models exist.

## Design notes
| Spec item | Implementation |
|-----------|----------------|
| Users table | Django `User` (username, password hash, first_name = name, email, date_joined, is_active = Active/Inactive) + `accounts.Profile` (mobile, profile_image, bio) |
| Friend_Requests | `friends.FriendRequest` - unique per direction, no self-requests (DB constraint); friendship = accepted request, treated as mutual |
| Posts / Post_Emotions / Comments / Post_Reactions | `posts` app; one reaction per user per post (DB constraint) |
| ML_Models | `ai_services.MLModel`, filled by `register_models` |
| Admin | `/manage/` (staff only): dashboard, posts, flagged-post monitoring, user management |
| Reactions | Like / Dislike buttons; clicking the active one removes it, the other switches it |
| Strangers | Posts of non-friends return 404 for viewing, commenting and reacting |

Limits: the cyberbullying flag reflects the public dataset it was trained on and can be wrong in both directions; images are stored but not analysed.
