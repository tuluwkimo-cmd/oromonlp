"""OromoNLP: a small, dependency-free text toolkit for Afaan Oromoo."""
from .preprocessing import clean, find_issues, normalize
from .tokenization import sentences, tokenize, words
from .analytics import analyze, compare
from .spelling import LengthChecker, skeleton
from .langid import CharNgramNB

__version__ = "0.1.0"
__all__ = ["clean", "find_issues", "normalize", "sentences", "tokenize", "words",
           "analyze", "compare", "LengthChecker", "skeleton", "CharNgramNB"]
