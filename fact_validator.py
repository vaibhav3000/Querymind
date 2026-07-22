"""
QueryMind - Fact Validator Layer
Sanity checks findings and interpretations against raw rows to prevent hallucinations.
"""
import re
from typing import List, Dict, Any
from pydantic import BaseModel

class FactCheckResult(BaseModel):
    passed: bool
    warnings: List[str] = []

class FactValidator:
    """
    Validates reasoning findings against actual raw rows.
    Checks that capitalized keywords and numbers exist as cell values/substrings.
    """

    def validate(self, findings: List[str], interpretation: str, rows: List[Dict[str, Any]]) -> FactCheckResult:
        if not rows:
            return FactCheckResult(passed=True)
            
        warnings = []
        
        # Flatten all row values to strings for easy search
        flat_row_values = []
        for r in rows:
            for val in r.values():
                if val is not None:
                    flat_row_values.append(str(val).lower())
                    
        # Helper to check if a word/number is present in the flat values
        def term_exists(term: str) -> bool:
            term_lower = term.lower()
            for r_val in flat_row_values:
                if term_lower in r_val:
                    return True
            return False

        # Gather all text to inspect
        all_text = " ".join(findings) + " " + interpretation
        
        # 1. Extract floats: e.g. 2.1, 95000.50
        floats = re.findall(r'\b\d+\.\d+\b', all_text)
        
        # 2. Extract large integers (3+ digits): e.g. 450, 1000
        ints = re.findall(r'\b\d{3,}\b', all_text)
        
        # 3. Extract capitalized words (representing products, countries, categories)
        # Match words starting with capital letter, at least 3 chars long, to ignore short words
        cap_words = re.findall(r'\b[A-Z][a-zA-Z0-9_-]{2,}\b', all_text)
        
        # Deduplicate and check candidates
        unverified_floats = [f for f in set(floats) if not term_exists(f)]
        unverified_ints = [i for i in set(ints) if not term_exists(i)]
        unverified_words = [w for w in set(cap_words) if not term_exists(w)]
        
        # Add warnings for unverified items
        for f in unverified_floats:
            warnings.append(f"Metric value '{f}' mentioned in findings could not be verified in the raw data rows.")
        for i in unverified_ints:
            warnings.append(f"Count/number '{i}' mentioned in findings could not be verified in the raw data rows.")
            
        # Filter out common false positives for words (e.g. English words starting a sentence)
        common_positives = {
            "during", "these", "there", "those", "while", "where", "which", 
            "product", "reviews", "order", "orders", "customer", "customers", 
            "highest", "lowest", "average", "total", "value", "demo", "dataset",
            "retrieved", "query", "results", "data", "found", "records", "see"
        }
        for w in unverified_words:
            if w.lower() not in common_positives:
                warnings.append(f"Entity '{w}' mentioned in findings could not be verified in the raw data rows.")
                
        passed = len(warnings) == 0
        return FactCheckResult(passed=passed, warnings=warnings)
