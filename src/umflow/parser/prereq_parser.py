"""Recursive-descent parser for UMich enforced & advisory prerequisite strings.

Handles real-world UMich Bulletin patterns:
- Boolean expressions with parentheses: "(EECS 203 or EECS 270) and EECS 280"
- Implicit subject inheritance: "MATH 115 or 116 or 215" -> MATH 115 | MATH 116 | MATH 215
- Co-requisites: "preceded or accompanied by: PHYSICS 240 or PHYSICS 260"
- Exclusion/boilerplate stripping: "No credit in ...", "No OP/F", "Minimum grade ...",
  "or graduate standing", "junior or above" (captured separately as standing_note)
- Scope simplification: prunes legacy/honors OR-alternatives not in scope when an
  in-scope CE course is present in the same OR-group.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from umflow.models import AndExpr, CourseRef, OrExpr, PrereqExpr, normalize_course_code

# Known UMich subject prefixes (2-10 uppercase letters, excluding English stopwords)
_NON_SUBJECT_WORDS = {
    "AND",
    "OR",
    "NO",
    "NONE",
    "OP",
    "F",
    "C",
    "B",
    "A",
    "IN",
    "OF",
    "BY",
    "FOR",
    "TO",
    "THE",
    "WITH",
    "AT",
    "LEAST",
    "BETTER",
    "ABOVE",
    "ONLY",
    "NOT",
    "BOTH",
    "ONE",
    "TWO",
    "ALL",
    "ANY",
    "GPA",
    "MIN",
    "MINIMUM",
    "GRADE",
    "GRAD",
    "UNDERGRAD",
    "JUNIOR",
    "SENIOR",
    "SOPHOMORE",
    "FRESHMAN",
    "STANDING",
    "PERMISSION",
    "INSTRUCTOR",
    "PRECEDED",
    "ACCOMPANIED",
    "CONCURRENT",
    "CREDIT",
    "CREDITS",
    "COURSE",
    "COURSES",
    "EQUIVALENT",
    "DEPARTMENT",
    "ENROLLMENT",
    "PROGRAM",
    "MAJOR",
    "MINOR",
    "STUDENT",
    "STUDENTS",
    "MAY",
    "CANNOT",
    "RECEIVE",
    "TAKEN",
    "EITHER",
    "FROM",
    "LEVEL",
    "CONSENT",
    "ADVISOR",
    "ADVISORY",
    "ENFORCED",
    "PREREQUISITE",
    "PREREQUISITES",
    "COREQUISITE",
    "SEMESTER",
    "TERM",
    "FALL",
    "WINTER",
    "SPRING",
    "SUMMER",
    "CSE",
    "ECE",
    "CE",
    "EE",
    "CS",
    "COE",
    "LSA",
    "ENG",
    "BS",
    "BSE",
    "MS",
    "PHD",
}

_STANDING_PATTERNS = [
    re.compile(r"\b(senior\s+(?:standing|or\s+above|and\s+above))\b", re.I),
    re.compile(r"\b(junior\s+(?:standing|or\s+above|and\s+above))\b", re.I),
    re.compile(r"\b(sophomore\s+(?:standing|or\s+above|and\s+above))\b", re.I),
    re.compile(r"\b(graduate\s+standing(?:\s+in\s+[A-Za-z]+)?)\b", re.I),
]


@dataclass(frozen=True)
class ParsedPrereq:
    expr: PrereqExpr | None
    standing_note: str = ""


def parse_prerequisite(raw_text: str) -> ParsedPrereq:
    """Parse a raw UMich prerequisite string into a structured AST + standing note."""
    if not raw_text:
        return ParsedPrereq(expr=None)

    text = raw_text.strip()
    if re.fullmatch(r"(?:none|n/a)\.?", text, re.I):
        return ParsedPrereq(expr=None)

    standing_note = _extract_standing_note(text)
    cleaned = _preprocess_text(text)
    if not cleaned:
        return ParsedPrereq(expr=None, standing_note=standing_note)

    tokens = _tokenize(cleaned)
    if not tokens:
        return ParsedPrereq(expr=None, standing_note=standing_note)

    parser = _RecursiveDescentParser(tokens)
    expr = parser.parse()
    expr = normalize_expr(expr) if expr is not None else None
    return ParsedPrereq(expr=expr, standing_note=standing_note)


def _extract_standing_note(text: str) -> str:
    for pat in _STANDING_PATTERNS:
        m = pat.search(text)
        if m:
            note = re.sub(r"\s+", " ", m.group(1)).strip()
            # Avoid surfacing "or graduate standing" as a requirement for undergrads
            if not re.search(r"or\s+graduate\s+standing", text, re.I):
                return note.capitalize()
            if "graduate" not in note.lower():
                return note.capitalize()
    return ""


def _preprocess_text(text: str) -> str:
    """Strip non-prerequisite clauses and normalize syntax for tokenization."""
    # Remove sentence-level boilerplate and negative credit exclusions
    s = text

    # Strip "Cannot receive credit for ..." and "Credit Exclusions: ..."
    s = re.sub(r"Cannot\s+receive\s+credit\s+for[^.;]*[.;]?", " ", s, flags=re.I)
    s = re.sub(r"Credit\s+Exclusions?\s*:.*", " ", s, flags=re.I)
    s = re.sub(r"No\s+credit\s+(?:in|for|granted\s+to)[^.;]*[.;]?", " ", s, flags=re.I)
    s = re.sub(
        r"Student\s+may\s+only\s+receive\s+credit[^.;]*[.;]?", " ", s, flags=re.I
    )

    # Strip grade & enrollment policy tails
    s = re.sub(
        r"\(\s*(?:minimum\s+grade\s+of\s+)?[A-D][+-]?\s+or\s+better[^)]*\)",
        " ",
        s,
        flags=re.I,
    )
    s = re.sub(r"Minimum\s+grade\s+requirement[^.;]*[.;]?", " ", s, flags=re.I)
    s = re.sub(r"Minimum\s+GPA\s+of[^.;]*?(?=\band\b|\bor\b|[.;]|$)", " ", s, flags=re.I)
    s = re.sub(r"Enrollment\s+in\s+one\s+minor[^.;]*[.;]?", " ", s, flags=re.I)
    s = re.sub(r"\bwith\s+a\s+grade\s+of\s+[A-D][+-]?\s+or\s+better\b", " ", s, flags=re.I)
    s = re.sub(r"\bNo\s+OP/F\b", " ", s, flags=re.I)
    s = re.sub(r"\bor\s+graduate\s+standing(?:\s+in\s+[A-Za-z& ]+)?", " ", s, flags=re.I)
    s = re.sub(r"\bgraduate\s+standing(?:\s+in\s+[A-Za-z& ]+)?", " ", s, flags=re.I)
    s = re.sub(
        r"\b(?:and\s+)?(?:senior|junior|sophomore|freshman)\s+(?:standing|or\s+above|and\s+above)\b",
        " ",
        s,
        flags=re.I,
    )
    s = re.sub(r"\b(?:or\s+)?permission\s+of\s+(?:the\s+)?instructor\b", " ", s, flags=re.I)
    s = re.sub(r"\b(?:or\s+)?equivalent\b", " ", s, flags=re.I)

    # Normalize square brackets to parentheses (e.g. ECE 549: "[(MATH 214 or EECS 245) and ...]")
    s = s.replace("[", "(").replace("]", ")")
    # Fix missing space after "or" before catalog number (e.g. "or438" in EECS 400)
    s = re.sub(r"\bor(\d{3}[A-Za-z]?)\b", r"or \1", s, flags=re.I)

    # Normalize co-requisite phrases to a single marker token COREQ
    s = re.sub(
        r"\b(?:preceded\s+or\s+accompanied\s+by|accompanied\s+by|concurrent\s+enrollment\s+in|co-?requisite\s*:?)\s*:?",
        " COREQ ",
        s,
        flags=re.I,
    )

    # Normalize slash between two course numbers e.g. "EECS 203/270" or "EECS 203 / MATH 465"
    s = re.sub(r"\s*/\s*", " or ", s)

    # Expand implicit subject inheritance:
    # e.g., "MATH 115 or 116 or 215" -> "MATH 115 or MATH 116 or MATH 215"
    # and "EECS 270, 280, and 370" -> "EECS 270, EECS 280, and EECS 370"
    s = _expand_implicit_subjects(s)

    return s.strip()


def _expand_implicit_subjects(text: str) -> str:
    """Propagate the last-seen subject prefix to bare 3-digit catalog numbers."""
    # Match connectors BEFORE subject+number so "or 116" splits into ("or", "116")
    pattern = re.compile(
        r"(\b(?:and|or|COREQ)\b)"  # Connectors (must precede subject+number)
        r"|([A-Za-z]{2,10})\s+(\d{3}[A-Za-z]?)\b"  # Full course code
        r"|(\b\d{3}[A-Za-z]?\b)"  # Bare catalog number
        r"|([();,.])",  # Punctuation
        re.I,
    )

    last_subject: str | None = None
    out: list[str] = []
    pos = 0

    for m in pattern.finditer(text):
        # Preserve gap text
        gap = text[pos : m.start()]
        if gap.strip():
            # Reset subject if unrelated prose intervenes
            if not re.fullmatch(r"[\s:,;.-]+", gap):
                last_subject = None
        out.append(gap)
        pos = m.end()

        if m.group(1):
            out.append(m.group(1))
        elif m.group(2) and m.group(3):
            subj = m.group(2).upper()
            num = m.group(3).upper()
            if subj not in _NON_SUBJECT_WORDS:
                last_subject = subj
                out.append(f"{subj} {num}")
            else:
                out.append(m.group(0))
        elif m.group(4):
            num = m.group(4).upper()
            if last_subject:
                out.append(f"{last_subject} {num}")
            else:
                out.append(num)
        elif m.group(5):
            punct = m.group(5)
            if punct in (";", "."):
                last_subject = None
            out.append(punct)

    out.append(text[pos:])
    return "".join(out)


@dataclass(frozen=True)
class _Token:
    kind: str  # COURSE, AND, OR, LPAREN, RPAREN, COREQ, COMMA, SEMI
    value: str


_TOKEN_RE = re.compile(
    r"(?P<COURSE>\b[A-Z]{2,10}\s+\d{3}[A-Z]?\b)"
    r"|(?P<COREQ>\bCOREQ\b)"
    r"|(?P<AND>\band\b|&)"
    r"|(?P<OR>\bor\b)"
    r"|(?P<LPAREN>\()"
    r"|(?P<RPAREN>\))"
    r"|(?P<SEMI>;|\.)"
    r"|(?P<COMMA>,)",
    re.I,
)


def _tokenize(text: str) -> list[_Token]:
    raw_tokens: list[_Token] = []
    for m in _TOKEN_RE.finditer(text):
        kind = m.lastgroup
        val = m.group(0)
        if kind == "COURSE":
            subj = val.split()[0].upper()
            if subj in _NON_SUBJECT_WORDS:
                continue
            raw_tokens.append(_Token("COURSE", normalize_course_code(val)))
        elif kind:
            raw_tokens.append(_Token(kind, val.upper()))

    # Convert structural commas/semicolons into AND/OR based on neighbor context
    tokens: list[_Token] = []
    for i, tok in enumerate(raw_tokens):
        if tok.kind == "SEMI":
            # Skip semicolon if immediately followed by an explicit operator (e.g., "; or EECS 403")
            nxt = raw_tokens[i + 1] if i + 1 < len(raw_tokens) else None
            if nxt and nxt.kind in ("AND", "OR", "RPAREN", "SEMI", "COMMA"):
                continue
            if tokens and tokens[-1].kind in ("COURSE", "RPAREN"):
                tokens.append(_Token("AND", "AND"))
        elif tok.kind == "COMMA":
            # Look ahead: ", and" or ", or" -> skip comma; otherwise infer from upcoming connector
            nxt = raw_tokens[i + 1] if i + 1 < len(raw_tokens) else None
            if nxt and nxt.kind in ("AND", "OR", "RPAREN", "SEMI", "COMMA"):
                continue
            if not tokens or tokens[-1].kind not in ("COURSE", "RPAREN"):
                continue
            # Peek forward in current paren depth for explicit OR vs AND
            inferred = _infer_comma_operator(raw_tokens, i + 1)
            tokens.append(_Token(inferred, inferred))
        else:
            tokens.append(tok)

    # Clean up dangling / duplicate operators and empty parens
    return _sanitize_tokens(tokens)


def _infer_comma_operator(tokens: list[_Token], start: int) -> str:
    depth = 0
    for tok in tokens[start:]:
        if tok.kind == "LPAREN":
            depth += 1
        elif tok.kind == "RPAREN":
            if depth == 0:
                break
            depth -= 1
        elif depth == 0:
            if tok.kind == "OR":
                return "OR"
            if tok.kind in ("AND", "SEMI"):
                return "AND"
    return "AND"


def _sanitize_tokens(tokens: list[_Token]) -> list[_Token]:
    # Iteratively clean empty parens and invalid adjacent/leading/trailing operators
    cur = list(tokens)
    for _ in range(5):
        out: list[_Token] = []
        i = 0
        while i < len(cur):
            tok = cur[i]
            # Drop empty ()
            if (
                tok.kind == "LPAREN"
                and i + 1 < len(cur)
                and cur[i + 1].kind == "RPAREN"
            ):
                i += 2
                continue
            # Drop leading AND/OR or AND/OR right after LPAREN/AND/OR/COREQ
            if tok.kind in ("AND", "OR"):
                if not out or out[-1].kind in ("LPAREN", "AND", "OR", "COREQ"):
                    i += 1
                    continue
            # Drop AND/OR right before RPAREN
            if tok.kind == "RPAREN" and out and out[-1].kind in ("AND", "OR", "COREQ"):
                out.pop()
                continue
            # Drop trailing COREQ with nothing after
            if tok.kind == "COREQ" and (
                i + 1 >= len(cur) or cur[i + 1].kind not in ("COURSE", "LPAREN")
            ):
                i += 1
                continue
            # Insert implicit AND between two adjacent COURSE/RPAREN and COURSE/LPAREN/COREQ
            if (
                out
                and out[-1].kind in ("COURSE", "RPAREN")
                and tok.kind in ("COURSE", "LPAREN", "COREQ")
            ):
                out.append(_Token("AND", "AND"))
            out.append(tok)
            i += 1

        while out and out[-1].kind in ("AND", "OR", "COREQ", "LPAREN"):
            out.pop()
        while out and out[0].kind in ("AND", "OR", "RPAREN"):
            out.pop(0)

        if out == cur:
            break
        cur = out

    # Balance unmatched parentheses
    balance = 0
    balanced: list[_Token] = []
    for tok in cur:
        if tok.kind == "LPAREN":
            balance += 1
            balanced.append(tok)
        elif tok.kind == "RPAREN":
            if balance > 0:
                balance -= 1
                balanced.append(tok)
        else:
            balanced.append(tok)
    for _ in range(balance):
        balanced.append(_Token("RPAREN", ")"))

    return balanced


class _RecursiveDescentParser:
    """Grammar:
        expr     := or_expr
        or_expr  := and_expr (OR and_expr)*
        and_expr := atom (AND atom)*
        atom     := COREQ? (COURSE | LPAREN expr RPAREN)

    Note on precedence: in UMich prose like "(A or B) and C", parentheses make
    grouping explicit; without parens, "A and B or C" is relatively rare, and
    standard boolean precedence (AND binds tighter than OR) handles "A or B and C".
    """

    def __init__(self, tokens: list[_Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _peek(self) -> _Token | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _consume(self) -> _Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse(self) -> PrereqExpr | None:
        if not self.tokens:
            return None
        expr = self._parse_or(coreq=False)
        # If extra tokens remain due to malformed text, combine them with AND
        while self._peek() is not None:
            if self._peek().kind in ("AND", "OR", "RPAREN"):
                self._consume()
                continue
            extra = self._parse_or(coreq=False)
            if extra is not None:
                expr = AndExpr((expr, extra)) if expr is not None else extra
        return expr

    def _parse_or(self, coreq: bool) -> PrereqExpr | None:
        left = self._parse_and(coreq=coreq)
        if left is None:
            return None
        items: list[PrereqExpr] = [left]
        while self._peek() is not None and self._peek().kind == "OR":
            self._consume()
            right = self._parse_and(coreq=coreq)
            if right is not None:
                items.append(right)
        return items[0] if len(items) == 1 else OrExpr(tuple(items))

    def _parse_and(self, coreq: bool) -> PrereqExpr | None:
        left = self._parse_atom(coreq=coreq)
        if left is None:
            return None
        items: list[PrereqExpr] = [left]
        while self._peek() is not None and self._peek().kind == "AND":
            self._consume()
            right = self._parse_atom(coreq=coreq)
            if right is not None:
                items.append(right)
        return items[0] if len(items) == 1 else AndExpr(tuple(items))

    def _parse_atom(self, coreq: bool) -> PrereqExpr | None:
        tok = self._peek()
        if tok is None:
            return None

        local_coreq = coreq
        if tok.kind == "COREQ":
            self._consume()
            local_coreq = True
            tok = self._peek()
            if tok is None:
                return None

        if tok.kind == "COURSE":
            self._consume()
            # If COREQ precedes an OR-chain without parens e.g.
            # "preceded or accompanied by: PHYSICS 240 or PHYSICS 260"
            if local_coreq and not coreq and self._peek() and self._peek().kind == "OR":
                items: list[PrereqExpr] = [CourseRef(tok.value, coreq=True)]
                while self._peek() is not None and self._peek().kind == "OR":
                    self._consume()
                    nxt = self._parse_atom(coreq=True)
                    if nxt is not None:
                        items.append(nxt)
                return items[0] if len(items) == 1 else OrExpr(tuple(items))
            return CourseRef(tok.value, coreq=local_coreq)

        if tok.kind == "LPAREN":
            self._consume()
            inner = self._parse_or(coreq=local_coreq)
            if self._peek() is not None and self._peek().kind == "RPAREN":
                self._consume()
            return inner

        # Skip unexpected token safely
        self._consume()
        return self._parse_atom(coreq=local_coreq)


# --- AST Normalization & Scope Simplification ---


def normalize_expr(expr: PrereqExpr | None) -> PrereqExpr | None:
    """Flatten nested AND/OR nodes, deduplicate identical children, and unwrap singletons."""
    if expr is None or isinstance(expr, CourseRef):
        return expr

    if isinstance(expr, AndExpr):
        flat: list[PrereqExpr] = []
        for child in expr.children:
            norm = normalize_expr(child)
            if norm is None:
                continue
            if isinstance(norm, AndExpr):
                flat.extend(norm.children)
            else:
                flat.append(norm)
        deduped = _dedupe_children(flat)
        if not deduped:
            return None
        if len(deduped) == 1:
            return deduped[0]
        return AndExpr(tuple(deduped))

    if isinstance(expr, OrExpr):
        flat_or: list[PrereqExpr] = []
        for child in expr.children:
            norm = normalize_expr(child)
            if norm is None:
                continue
            if isinstance(norm, OrExpr):
                flat_or.extend(norm.children)
            else:
                flat_or.append(norm)
        deduped_or = _dedupe_children(flat_or)
        if not deduped_or:
            return None
        if len(deduped_or) == 1:
            return deduped_or[0]
        return OrExpr(tuple(deduped_or))

    return expr


def _dedupe_children(children: list[PrereqExpr]) -> list[PrereqExpr]:
    seen: list[PrereqExpr] = []
    seen_codes: dict[str, int] = {}
    for ch in children:
        if isinstance(ch, CourseRef):
            if ch.code in seen_codes:
                # If both prereq and coreq appear for same course, keep strict prereq (coreq=False)
                idx = seen_codes[ch.code]
                prev = seen[idx]
                if isinstance(prev, CourseRef) and prev.coreq and not ch.coreq:
                    seen[idx] = ch
                continue
            seen_codes[ch.code] = len(seen)
            seen.append(ch)
        else:
            if ch not in seen:
                seen.append(ch)
    return seen


def simplify_expr_for_scope(
    expr: PrereqExpr | None,
    in_scope: set[str],
    drop_self: str | None = None,
    preferred_scope: set[str] | None = None,
) -> PrereqExpr | None:
    """Prune out-of-scope legacy/honors OR-alternatives when in-scope options exist.

    Example:
      - "(EECS 270 or CMPTRSC 270)" with EECS 270 in_scope -> CourseRef("EECS 270")
      - "(EECS 203 or EECS 270 or MATH 465 or MATH 565)" -> OrExpr((EECS 203, EECS 270))
      - "MATH 115 or MATH 116 or MATH 119 or ..." -> prefers lowest-level or in-scope MATH
    """
    if expr is None:
        return None

    res = _prune_expr(expr, in_scope, drop_self, preferred_scope)
    return normalize_expr(res)


def _is_fully_in_scope(expr: PrereqExpr, in_scope: set[str]) -> bool:
    return expr.referenced_courses().issubset(in_scope)


def _prune_expr(
    expr: PrereqExpr,
    in_scope: set[str],
    drop_self: str | None,
    preferred_scope: set[str] | None = None,
) -> PrereqExpr | None:
    if isinstance(expr, CourseRef):
        if drop_self and expr.code == drop_self:
            return None
        return expr

    if isinstance(expr, AndExpr):
        kept = []
        for child in expr.children:
            pruned = _prune_expr(child, in_scope, drop_self, preferred_scope)
            if pruned is not None:
                kept.append(pruned)
        if not kept:
            return None
        return kept[0] if len(kept) == 1 else AndExpr(tuple(kept))

    if isinstance(expr, OrExpr):
        pruned_children = [
            p
            for child in expr.children
            if (p := _prune_expr(child, in_scope, drop_self, preferred_scope)) is not None
        ]
        if not pruned_children:
            return None

        # If at least one branch is completely within in_scope, keep only in-scope branches!
        in_scope_branches = [
            ch for ch in pruned_children if _is_fully_in_scope(ch, in_scope)
        ]
        if in_scope_branches:
            # Special cleanup: if an OR group contains a whole linear math chain
            # like "MATH 115 or MATH 116 or MATH 215 or MATH 216" (as in EECS 203),
            # keep only the foundational entry course(s) rather than 4 redundant arrows.
            in_scope_branches = _collapse_redundant_math_ladder(in_scope_branches)
            # For large multi-way choice lists (e.g. choosing 1 of 7 MDE capstones for EECS 400),
            # narrow to the active track's preferred_scope when it matches at least one option.
            if preferred_scope and len(in_scope_branches) >= 4:
                pref_branches = [
                    ch for ch in in_scope_branches if _is_fully_in_scope(ch, preferred_scope)
                ]
                if pref_branches:
                    in_scope_branches = pref_branches
            if len(in_scope_branches) == 1:
                return in_scope_branches[0]
            return OrExpr(tuple(in_scope_branches))

        # Otherwise keep original branches (e.g. for an arbitrary out-of-CE course)
        if len(pruned_children) == 1:
            return pruned_children[0]
        return OrExpr(tuple(pruned_children))

    return expr


_MATH_LADDER = ["MATH 115", "MATH 116", "MATH 215", "MATH 216"]


def _collapse_redundant_math_ladder(branches: list[PrereqExpr]) -> list[PrereqExpr]:
    """If an OR-group contains MATH 115 alongside higher calc courses (116/215/216),
    drop the redundant higher calculus courses since MATH 115 is already the base prereq."""
    course_codes = {
        b.code for b in branches if isinstance(b, CourseRef)
    }
    if "MATH 115" in course_codes and len(course_codes & set(_MATH_LADDER)) >= 2:
        redundant = {"MATH 116", "MATH 215", "MATH 216", "MATH 214", "MATH 217"}
        return [
            b
            for b in branches
            if not (isinstance(b, CourseRef) and b.code in redundant)
        ]
    return branches
