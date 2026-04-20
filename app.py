from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
import bcrypt
from config import Config
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)

# ------------------ MODELS ------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True)
    password_hash = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    analyses = db.relationship('Analysis', backref='user', lazy=True)

class Analysis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    input_text = db.Column(db.Text, nullable=False)
    sentiment_label = db.Column(db.String(20))
    sentiment_score = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ------------------ HELPERS ------------------

def mock_sentiment(text):
    """Mock sentiment analysis — replace with real ML model later."""
    text_lower = text.lower()
    positive_words = ['good', 'great', 'happy', 'love', 'excellent', 'wonderful', 'amazing', 'fantastic', 'best', 'joy']
    negative_words = ['bad', 'hate', 'terrible', 'awful', 'worst', 'horrible', 'sad', 'angry', 'poor', 'disappointing']
    
    pos = sum(1 for w in positive_words if w in text_lower)
    neg = sum(1 for w in negative_words if w in text_lower)

    if pos > neg:
        return "Positive", 0.82
    elif neg > pos:
        return "Negative", 0.76
    else:
        return "Neutral", 0.55

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ------------------ ROUTES ------------------

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('analyze'))
    
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').encode('utf-8')
        
        user = User.query.filter_by(username=username).first()
        
        if user and bcrypt.checkpw(password, user.password_hash.encode('utf-8') if isinstance(user.password_hash, str) else user.password_hash):
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('analyze'))
        else:
            error = 'Invalid username or password.'
    
    return render_template('login.html', error=error)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('analyze'))

    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').encode('utf-8')

        if User.query.filter_by(username=username).first():
            error = 'Username already taken.'
        elif User.query.filter_by(email=email).first():
            error = 'Email already registered.'
        else:
            hashed = bcrypt.hashpw(password, bcrypt.gensalt())
            user = User(username=username, email=email, password_hash=hashed.decode('utf-8'))
            db.session.add(user)
            db.session.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))

    return render_template('register.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/analyze', methods=['GET', 'POST'])
@login_required
def analyze():
    result = None
    label = None
    score = None
    input_text = ''

    if request.method == 'POST':
        input_text = request.form.get('text', '').strip()
        if input_text:
            label, score = mock_sentiment(input_text)
            result = label
            # Save to DB
            analysis = Analysis(
                user_id=session['user_id'],
                input_text=input_text,
                sentiment_label=label,
                sentiment_score=score
            )
            db.session.add(analysis)
            db.session.commit()

    return render_template('analyze.html', result=result, label=label, score=score, input_text=input_text)

@app.route('/history')
@login_required
def history():
    records = Analysis.query.filter_by(user_id=session['user_id']).order_by(Analysis.created_at.desc()).all()
    return render_template('history.html', records=records)

@app.route('/profile')
@login_required
def profile():
    user = User.query.get(session['user_id'])
    total = Analysis.query.filter_by(user_id=user.id).count()
    pos = Analysis.query.filter_by(user_id=user.id, sentiment_label='Positive').count()
    neg = Analysis.query.filter_by(user_id=user.id, sentiment_label='Negative').count()
    neu = Analysis.query.filter_by(user_id=user.id, sentiment_label='Neutral').count()
    return render_template('profile.html', user=user, total=total, pos=pos, neg=neg, neu=neu)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
