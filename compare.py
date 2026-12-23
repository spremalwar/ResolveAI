"""Optional classifier benchmark. Models are ephemeral."""

from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

from engine import GUIDES, TRAIN, read

if __name__ == "__main__":
    gold = {r["id"]: r["queue"] for r in GUIDES}
    cases = [r for r in read("eval.csv") if r["guide"]]
    for clf in [
        LogisticRegression(),
        MultinomialNB(),
        RandomForestClassifier(random_state=42),
    ]:
        pipe = make_pipeline(TfidfVectorizer(ngram_range=(1, 2)), clf)
        pipe.fit([r["text"] for r in TRAIN], [r["queue"] for r in TRAIN])
        pred = pipe.predict([r["text"] for r in cases])
        print(type(clf).__name__)
        print(
            classification_report(
                [gold[r["guide"]] for r in cases], pred, zero_division=0
            )
        )
