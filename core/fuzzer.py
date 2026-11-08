#!/usr/bin/env python3
import sys
import json
import re

def advanced_fuzz_check(raw_input):
    """
    Layer 0 Advanced Gateway: Structural sanitation filter.
    Intercepts and drops multi-vector injection patterns at line-rate.
    """
    # 1. Enforce strict size limitations immediately
    if len(raw_input) < 10 or len(raw_input) > 2048:
        return {"status": "FUZZ_REJECTED", "reason": "CRITICAL_BOUNDS_VIOLATION"}
        
    # 2. Advanced Signature Threat Matrix
    malicious_regex_patterns = [
        r"\.\./",                      # Directory Traversal
        r"(union\s+select|select\s+\*|drop\s+table)", # SQL Injection signatures
        r"(<script|javascript:|onerror=)", # Cross-Site Scripting (XSS)
        r"(/etc/passwd|boot\.ini|win\.ini)", # Local File Inclusion (LFI) targets
        r"(exec\s+|system\s*\(|cmd\.exe)" # Remote Code Execution signatures
    ]
    
    # Audit incoming packet data against the threat regex array
    for pattern in malicious_regex_patterns:
        if re.search(pattern, raw_input, re.IGNORECASE):
            return {"status": "FUZZ_BLOCKED", "reason": "ADVANCED_SIGNATURE_MATCHED"}
            
    try:
        # Validate data integrity as clean standard JSON
        json.loads(raw_input)
        return raw_input
    except json.JSONDecodeError:
        return {"status": "FUZZ_BLOCKED", "reason": "STRUCTURAL_MALFORMATION"}

if __name__ == "__main__":
    for line in sys.stdin:
        result = advanced_fuzz_check(line.strip())
        if isinstance(result, dict):
            print(json.dumps(result))
        else:
            print(result)
