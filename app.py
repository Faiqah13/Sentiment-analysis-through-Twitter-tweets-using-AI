from flask import Flask, render_template, request, redirect, url_for
from models import db, KeywordAnalysis
import nltk
from nltk.corpus import opinion_lexicon
from sqlalchemy import func


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///analysis.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

nltk.download('opinion_lexicon')
positive_words = opinion_lexicon.positive()
negative_words = opinion_lexicon.negative()

def create_tables_and_insert_data():
    print("Creating tables and inserting data...")
    db.create_all()

    keywords = [(word, "Positive") for word in positive_words] + [(word, "Negative") for word in negative_words]

    for keyword, analysis in keywords:
        if not KeywordAnalysis.query.filter_by(keyword=keyword).first():
            new_keyword = KeywordAnalysis(keyword=keyword, analysis=analysis)
            db.session.add(new_keyword)

    db.session.commit()

with app.app_context():
    create_tables_and_insert_data()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        text = request.form['text']
        return redirect(url_for('result', text=text))
    return render_template('index.html')

@app.route('/result')
def result():
    text = request.args.get('text', '')
    analysis_result = analyze_text(text)
    return render_template('result.html', text=text, analysis=analysis_result)

@app.route('/examples')
def examples():
    examples = KeywordAnalysis.query.order_by(func.random()).limit(50).all()
    return render_template('examples.html', examples=examples)

def analyze_text(text):
    # Retrieve all keywords from the database
    keywords = KeywordAnalysis.query.all()
    
    # Split text into words
    words = text.split()
    
    # Create a list of keyword analyses for easy lookup
    keyword_analysis = {kw.keyword: kw.analysis for kw in keywords}
    
    # Check for negation words and their following keywords
    for i in range(len(words)):
        word = words[i].lower()
        
        # Check for negation
        if word in ["not", "don't"]:
            if i + 1 < len(words):  # Ensure there is a next word
                next_word = words[i + 1].lower()
                if next_word in keyword_analysis:
                    # If "not" or "don't" is followed by a keyword, reverse the analysis
                    return "Negative" if keyword_analysis[next_word] == "Positive" else "Positive"
    
    # Check for individual keywords without negation
    for keyword in keywords:
        if keyword.keyword in text:
            return keyword.analysis
    
    # Default return if no keywords found
    return "Neutral"


if __name__ == '__main__':
    app.run(debug=True)
