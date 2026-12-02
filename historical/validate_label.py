#!/usr/bin/env python3
"""
Validate judge_label.json format and content.

Usage:
    python validate_label.py <path/to/judge_label.json>
"""

import json
import sys
from pathlib import Path

# Valid L1 types
VALID_L1 = {"success", "timeout", "verifier_fail", "infra", "unknown"}

# Valid L2 prefixes (must match L1)
L2_PREFIXES = {
    "timeout": ["timeout.stuck_loop", "timeout.slow_progress", "timeout.tool_hang", "timeout.reasoning_failure"],
    "verifier_fail": [
        "verifier_fail.misunderstanding",
        "verifier_fail.knowledge_gap", 
        "verifier_fail.logic_error",
        "verifier_fail.incomplete",
        "verifier_fail.wrong_output",
        "verifier_fail.test_pollution",
    ],
    "infra": ["infra.network", "infra.daytona"],
    "unknown": ["unknown.insufficient_info"],  # unknown.* allows custom tags
}

REQUIRED_FIELDS = ["trial_name", "taxonomy_version", "judge_version", "l1", "confidence"]


def validate_label(label_path: str) -> tuple[bool, list[str]]:
    """Validate a judge_label.json file.
    
    Args:
        label_path: Path to the judge_label.json file
        
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    
    # Check file exists
    path = Path(label_path)
    if not path.exists():
        return False, [f"File not found: {label_path}"]
    
    # Parse JSON
    try:
        with open(path) as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        return False, [f"Invalid JSON: {e}"]
    
    # Check required fields
    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"Missing required field: {field}")
    
    if errors:
        return False, errors
    
    # Validate L1
    l1 = data.get("l1", "")
    if l1 not in VALID_L1:
        errors.append(f"Invalid L1 value: '{l1}'. Must be one of: {VALID_L1}")
        return False, errors
    
    # Validate confidence
    confidence = data.get("confidence", 0)
    if not isinstance(confidence, (int, float)) or confidence < 0 or confidence > 1:
        errors.append(f"Invalid confidence: {confidence}. Must be between 0.0 and 1.0")
    
    # For success, l2_primary, l2_secondary, cause should be empty
    if l1 == "success":
        if data.get("l2_primary"):
            errors.append("l2_primary should be empty for success")
        if data.get("l2_secondary") and len(data.get("l2_secondary", [])) > 0:
            errors.append("l2_secondary should be empty for success")
        if data.get("cause"):
            errors.append("cause should be empty for success")
    else:
        # For failures, validate l2_primary
        l2_primary = data.get("l2_primary", "")
        if not l2_primary:
            errors.append(f"l2_primary is required for failed tasks (l1={l1})")
        else:
            # Check L2 prefix matches L1
            if not l2_primary.startswith(f"{l1}."):
                errors.append(f"l2_primary '{l2_primary}' must start with '{l1}.'")
            
            # For non-unknown types, check if it's a known tag
            if l1 != "unknown":
                known_tags = L2_PREFIXES.get(l1, [])
                if l2_primary not in known_tags:
                    print(f"Warning: Unknown L2 tag '{l2_primary}'. Consider adding to taxonomy.")
        
        # Validate l2_secondary
        l2_secondary = data.get("l2_secondary", [])
        if not isinstance(l2_secondary, list):
            errors.append("l2_secondary must be a list")
        else:
            for tag in l2_secondary:
                if not tag.startswith(f"{l1}."):
                    errors.append(f"l2_secondary tag '{tag}' must start with '{l1}.'")
        
        # Check cause exists
        if not data.get("cause"):
            errors.append("cause is required for failed tasks")
    
    # Validate evidence format (optional but recommended)
    evidence = data.get("evidence", [])
    if evidence:
        if not isinstance(evidence, list):
            errors.append("evidence must be a list")
        else:
            for i, item in enumerate(evidence):
                if not isinstance(item, dict):
                    errors.append(f"evidence[{i}] must be an object")
                else:
                    if "source" not in item:
                        errors.append(f"evidence[{i}] missing 'source' field")
    
    return len(errors) == 0, errors


def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_label.py <path/to/judge_label.json>")
        sys.exit(1)
    
    label_path = sys.argv[1]
    is_valid, errors = validate_label(label_path)
    
    if is_valid:
        print(f"✅ {label_path} is valid")
        sys.exit(0)
    else:
        print(f"❌ {label_path} has validation errors:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
