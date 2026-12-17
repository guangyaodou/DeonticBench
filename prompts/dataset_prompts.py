import os
import re
from typing import Any, Dict, Tuple

from prompts.case_exemplars import (
    EXAMPLE_LEGAL_IR_ONE_SHOT,
    EXAMPLE_USCIS_ONE_SHOT,
    EXAMPLE_USCIS_ONE_SHOT_AAAI,
)

# ---------------------------------------------------------------------------
# Prompt version.
# Default: the released prompts (as listed in the paper's prompt appendix).
# DEONTIC_PROMPT=paper-runs: the exact prompts used for the results reported in the
# paper. They differ only in the Prolog prompts: no "Keep the program concise" line,
# and the earlier USCIS-AAO instructions and worked example. Direct prompts are identical.
# ---------------------------------------------------------------------------
CONCISE_LINE = (
    "Keep the program concise: state each fact and rule once; do not enumerate cases "
    "or repeat clauses. End your response right after the program."
)


def paper_runs_prompts() -> bool:
    return os.environ.get("DEONTIC_PROMPT", "").strip().lower() == "paper-runs"


def concise(prefix: str = "", suffix: str = "") -> str:
    """The concise-program instruction, or "" under DEONTIC_PROMPT=paper-runs."""
    return "" if paper_runs_prompts() else prefix + CONCISE_LINE + suffix

# ---------------------------------------------------------------------------
# AAAI three-label USCIS-AAO prompt pieces (Accepted / Dismissed / Remanded).
# Based on the AAAI supplementary ("USCIS-AAO Instructions" and "USCIS-AAO Required
# Prolog Program Tail"), refined to match the style of the fixed reference programs:
# facts preceded by quoted-record comments, cited rules, :- dynamic for conditions
# not established, and the short decision/main tail (no handle_undefined; a crash on
# an undefined predicate is scored as an abstention).
# ---------------------------------------------------------------------------
USCIS_DISPOSITION_DEFINITIONS = (
    "Accepted means the appeal or motion is sustained or otherwise resolved favorably by the AAO. "
    "Dismissed means the appeal or motion is dismissed or the prior denial remains in place. "
    "Remanded means the prior decision is withdrawn or vacated and the matter is returned for further "
    "proceedings or a new decision.\n"
)

USCIS_PROGRAM_RULES = (
    "Program must be self-executing under `swipl -f file.pl`.\n"
    "Output only the Prolog program; do not include a separate query or explanatory text.\n"
    "Define main/0 and end with exactly :- initialization(main, main).\n"
    "When executed, print exactly one token: Accepted, Dismissed, or Remanded.\n"
    "Encode each fact from the record as a Prolog fact, for example supplement_b_submitted_on_appeal. "
    "or reunification_not_viable(father, death). Precede each fact with a % comment quoting the sentence of the record that supports it.\n"
    "Before each rule, add a % comment citing its legal basis (statute, regulation, or precedent decision).\n"
    "Use arity 0 for derived yes/no conditions: write prong1_met, not prong1_met(true).\n"
    "Every predicate referenced in any rule body must be defined or declared. In SWI-Prolog, calling an undefined predicate raises an error, "
    "and the case is scored as an abstention. For a condition the record does not establish, declare it with :- dynamic name/0. so that it simply fails.\n"
    "Predicate names must contain only lowercase letters, digits, and underscores. "
    "Never use periods or hyphens inside a name (write u_s_officials, not u.s_officials).\n"
    "Define eligibility_met to capture all conditions necessary to accept the case (resolve it finally in the applicant's favor). "
    "Define remand_required to capture all conditions establishing that the prior decision must be withdrawn or vacated "
    "and the matter returned for further proceedings or a new decision.\n"
    "Always define both predicates. If the record presents no ground for remand, define remand_required :- fail. "
    "The predicates remand_required and eligibility_met describe mutually exclusive dispositions: if the record establishes "
    "a ground for remand, eligibility_met must not also succeed (exclude it with \\+), and vice versa.\n"
    "Keep the program concise (typically 30-80 lines): state each fact and rule once; do not enumerate cases or repeat clauses. "
    "End your response right after the program.\n"
    "Include the required program structure shown in the following box at the end of the program.\n"
)

USCIS_PROGRAM_TAIL = (
    "decision(Result) :-\n"
    "    (   remand_required -> Result = 'Remanded'\n"
    "    ;   eligibility_met -> Result = 'Accepted'\n"
    "    ;   Result = 'Dismissed'\n"
    "    ).\n"
    "\n"
    "main :- decision(R), writeln(R).\n"
    "\n"
    ":- initialization(main, main).\n"
)

# DEONTIC_PROMPT=paper-runs selects this earlier version, used for the paper's
# reported USCIS-AAO results. Default: the prompt above, aligned with the fixed
# reference programs.
# ---- paper-runs version ----
USCIS_PROGRAM_RULES_AAAI = (
    "For true/false or yes/no predicates, use arity 0. For example, use there_is_evidence. instead of there_is_evidence(true).\n"
    "Program must be self-executing under `swipl -f file.pl`.\n"
    "Output only the Prolog program; do not include a separate query or explanatory text.\n"
    "Define main/0 and end with exactly :- initialization(main, main).\n"
    "When executed, print exactly one token: Accepted, Dismissed, or Remanded.\n"
    "Every predicate referenced in any rule body must be defined somewhere in the program. "
    "In SWI-Prolog, calling an undefined predicate raises an error instead of failing. "
    "To represent that a condition is not established, define the predicate explicitly to fail rather than referencing an undefined name.\n"
    "Predicate names must contain only lowercase letters, digits, and underscores. "
    "Never use periods or hyphens inside a name (write u_s_officials, not u.s_officials).\n"
    "Define eligibility_met to capture all conditions necessary to accept the case (resolve it finally in the applicant's favor). "
    "Define remand_required to capture all conditions establishing that the prior decision must be withdrawn or vacated "
    "and the matter returned for further proceedings or a new decision.\n"
    "Always define both predicates. If the record presents no ground for remand, define remand_required :- fail. "
    "The predicates remand_required and eligibility_met describe mutually exclusive dispositions: if the record establishes "
    "a ground for remand, do not also derive full eligibility for final approval, and vice versa.\n"
    "Include the required program structure shown in the following box at the end of the program.\n"
)

USCIS_PROGRAM_TAIL_AAAI = (
    "decision(Result) :-\n"
    "    (   remand_required\n"
    "    ->  Result = 'Remanded'\n"
    "    ;   eligibility_met\n"
    "    ->  Result = 'Accepted'\n"
    "    ;   Result = 'Dismissed'\n"
    "    ).\n"
    "\n"
    "main :-\n"
    "    catch(\n"
    "        (   (   remand_required,\n"
    "                eligibility_met\n"
    "            ->  format(user_error, 'conflict: both remand_required and eligibility_met~n', [])\n"
    "            ;   true\n"
    "            ),\n"
    "            decision(Result),\n"
    "            writeln(Result)\n"
    "        ),\n"
    "        error(existence_error(procedure, PI), _),\n"
    "        handle_undefined(PI)\n"
    "    ).\n"
    "\n"
    "handle_undefined(Name/Arity) :-\n"
    "    (   current_predicate(Name/OtherArity),\n"
    "        OtherArity \\= Arity\n"
    "    ->  format('Programming error: called ~w/~w, but only ~w/~w is defined.~n',\n"
    "               [Name, Arity, Name, OtherArity])\n"
    "    ;   format('Lack of information: predicate ~w/~w is not defined.~n',\n"
    "               [Name, Arity])\n"
    "    ).\n"
    "\n"
    ":- initialization(main, main).\n"
)


def _uscis_prompt_parts(exemplars=None):
    if paper_runs_prompts():
        if exemplars is EXAMPLE_USCIS_ONE_SHOT:
            exemplars = EXAMPLE_USCIS_ONE_SHOT_AAAI
        return USCIS_PROGRAM_RULES_AAAI, USCIS_PROGRAM_TAIL_AAAI, exemplars
    return USCIS_PROGRAM_RULES, USCIS_PROGRAM_TAIL, exemplars


USCIS_INSTRUCTION_HEADER = (
    "You are an expert in the analysis of immigration appeals and you will parse these Administrative Appeals Office cases into Prolog code.\n"
    "Parse the facts and rules into Prolog code, ensuring that the program's output is exactly one of three dispositions: "
    "Accepted, Dismissed, or Remanded.\n"
    + USCIS_DISPOSITION_DEFINITIONS
)



def _uscis_question_block(case: Dict[str, Any]) -> str:
    """The case's own question (task instruction), shown after facts and rules."""
    q = str(case.get("question", "") or "").strip()
    return f"Question:\n{q}\n\n" if q else ""

def compose_prompt_source_legal_ir(statutes: str, case: Dict[str, Any]) -> str:
    statutes_text = case.get("statutes_text", statutes)
    return (
        f"### HousingQA Sample\n- state: {case.get('state', '')}\n- focus_year: 2021\n\n"
        f"## Statutes:\n{statutes_text}\n\n"
        f"## Question:\n{case['question']}\n\n"
        "Answer with one token: Yes or No. Then provide brief reasoning. "
        "Ensure your final answer is explicitly Yes or No."
    )


def compose_prompt_source_uscis(statutes: str, case: Dict[str, Any]) -> str:
    # Three-label direct prompt. The AAAI supplementary gives no USCIS direct
    # template; we keep the public harness structure and swap the two-label
    # tail for the AAAI three dispositions (+ their definitions).
    instruction = case.get("instruction", "").strip()
    return (
        f"{instruction}\n\n"
        + _uscis_question_block(case)
        + "Determine the AAO's final disposition: Accepted, Dismissed, or Remanded.\n"
        + USCIS_DISPOSITION_DEFINITIONS
        + "Do not output Prolog for this run. "
        "Output one token only: Accepted, Dismissed, or Remanded."
    )


def compose_prompt_standalone_prolog_legal_ir(statutes: str, case: Dict[str, Any]) -> str:
    statutes_text = case.get("statutes_text", statutes)
    return (
        "You are an expert US housing lawyer and senior SWI-Prolog engineer. "
        "Write a self-contained SWI-Prolog program that translates statutes and question facts.\n\n"
        f"### HousingQA Sample\n- state: {case.get('state', '')}\n- focus_year: 2021\n\n"
        f"### Question\n{case['question']}\n\n"
        f"### Natural Language Statutes\n{statutes_text}\n\n"
        "### Output requirements\n"
        "- Output one runnable ```prolog block only.\n"
        "- Define housing_answer(Result) where Result is yes or no.\n"
        "- Derive Result via statute predicates; do not hardcode.\n"
        "- The file must run correctly under swipl -f file.pl.\n"
        "- Define main/0 and end with exactly :- initialization(main, main).\n"
        "- main must print exactly: housing_answer(~w).\n"
        + concise("- ", "\n")
    )


def _extract_uscis_facts_rules(case: Dict[str, Any], statutes: str) -> Tuple[str, str]:
    facts = str(case.get("facts", "") or "").strip()
    rules = str(case.get("rules", "") or "").strip()
    if facts and rules:
        return facts, rules

    instruction = str(case.get("instruction", "") or "").strip()
    if instruction:
        facts_match = re.search(
            r"You are given the following facts:\s*(.*?)\s*You are given the following rules:\s*",
            instruction,
            flags=re.IGNORECASE | re.DOTALL,
        )
        rules_match = re.search(
            r"You are given the following rules:\s*(.*?)(?:For true/false or yes/no predicates|$)",
            instruction,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if facts_match and not facts:
            facts = facts_match.group(1).strip()
        if rules_match and not rules:
            rules = rules_match.group(1).strip()

    if not facts:
        facts = str(case.get("text", "") or "").strip()
    if not rules:
        rules = str(statutes or "").strip()
    return facts, rules


def compose_prompt_standalone_prolog_uscis(statutes: str, case: Dict[str, Any]) -> str:
    # USCIS-AAO instructions + required program tail (see the note at the top of the file).
    facts, rules = _extract_uscis_facts_rules(case, statutes)
    program_rules, program_tail, _ = _uscis_prompt_parts()
    return (
        USCIS_INSTRUCTION_HEADER
        + f"You are given the following facts:\n{facts}\n\n"
        f"You are given the following rules:\n{rules}\n\n"
        + _uscis_question_block(case)
        + program_rules
        + "\n"
        + program_tail
    )


def compose_prompt_prolog_legal_ir(
    statutes: str,
    case: Dict[str, Any],
    exemplars: str = EXAMPLE_LEGAL_IR_ONE_SHOT,
) -> str:
    statutes_text = case.get("statutes_text", statutes)
    return (
        "You are an expert US housing lawyer and senior SWI-Prolog engineer. "
        "Write a self-contained SWI-Prolog program that translates statutes and question facts.\n\n"
        "## Examples (format/style only - do NOT reuse their facts)\n"
        f"{exemplars}\n\n"
        f"### HousingQA Sample\n- state: {case.get('state', '')}\n- focus_year: 2021\n\n"
        f"### Question\n{case['question']}\n\n"
        f"### Natural Language Statutes\n{statutes_text}\n\n"
        "### Output requirements\n"
        "- Output one runnable ```prolog block only.\n"
        "- Define housing_answer(Result) where Result is yes or no.\n"
        "- Derive Result via statute predicates; do not hardcode.\n"
        "- The file must run correctly under swipl -f file.pl.\n"
        "- Define main/0 and end with exactly :- initialization(main, main).\n"
        "- main must print exactly: housing_answer(~w).\n"
        + concise("- ", "\n")
    )


def compose_prompt_prolog_uscis(
    statutes: str,
    case: Dict[str, Any],
    exemplars: str = EXAMPLE_USCIS_ONE_SHOT,
) -> str:
    # Few-shot = AAAI zero-shot instructions + one worked exemplar (three-label).
    facts, rules = _extract_uscis_facts_rules(case, statutes)
    program_rules, program_tail, exemplars = _uscis_prompt_parts(exemplars)
    return (
        USCIS_INSTRUCTION_HEADER
        + "\n## Examples (format/style only - do NOT reuse their facts)\n"
        f"{exemplars}\n\n"
        "## Current case to parse\n"
        f"You are given the following facts:\n{facts}\n\n"
        f"You are given the following rules:\n{rules}\n\n"
        + _uscis_question_block(case)
        + program_rules
        + "\n"
        + program_tail
    )
