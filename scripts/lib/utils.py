"""
Shared utility functions for trRosettaRNA MCP scripts.

These functions are extracted and simplified from repo/trRosettaRNA_v1.1/utils.py
to provide core functionality without repo dependencies.
"""

import numpy as np
import string
from pathlib import Path
from typing import Union


def parse_a3m(filename: Union[str, Path], limit: int = 20000, rm_query_gap: bool = True) -> np.ndarray:
    """
    Parse A3M format MSA file and convert to numerical array.

    Extracted and simplified from repo/trRosettaRNA_v1.1/utils.py:parse_a3m()

    Args:
        filename: Path to A3M file
        limit: Maximum number of sequences to read
        rm_query_gap: Remove positions where query has gaps

    Returns:
        MSA as numpy array with shape (n_seqs, seq_len)
    """
    seqs = []
    table = str.maketrans(dict.fromkeys(string.ascii_lowercase))

    # Read file line by line
    n = 0
    for line in open(filename, "r"):
        if line[0] != '>' and len(line.strip()) > 0:
            seqs.append(
                line.rstrip().replace('W', 'A').replace('R', 'A').replace('Y', 'C').replace('E', 'A').replace('I',
                                                                                                              'A').replace(
                    'P', 'G').replace('T', 'U').translate(table))
            n += 1
            if n == limit:
                break

    # Convert letters into numbers
    alphabet = np.array(list("AUCG-"), dtype='|S1').view(np.uint8)
    msa = np.array([list(s) for s in seqs], dtype='|S1').view(np.uint8)
    for i in range(alphabet.shape[0]):
        msa[msa == alphabet[i]] = i

    # Treat all unknown characters as gaps
    msa[msa > 4] = 4
    if rm_query_gap:
        return msa[:, msa[0] < 4]
    return msa


def ss2mat(ss_seq: str) -> np.ndarray:
    """
    Convert secondary structure string to contact matrix.

    Extracted and simplified from repo/trRosettaRNA_v1.1/utils.py:ss2mat()

    Args:
        ss_seq: Secondary structure in dot-bracket notation

    Returns:
        Contact matrix as numpy array with shape (L, L)
    """
    ss_mat = np.zeros((len(ss_seq), len(ss_seq)))
    stack = []
    stack1 = []
    stack2 = []
    stack3 = []
    stack_alpha = {alpha: [] for alpha in string.ascii_lowercase}

    def _close(stack, open_ch, close_ch):
        # Extract the matching opening position; raise a clear error when the
        # secondary structure contains an unmatched closing bracket.
        if not stack:
            raise ValueError(
                f"Unmatched closing '{close_ch}' in dot-bracket notation"
            )
        return stack.pop()

    for i, s in enumerate(ss_seq):
        if s == '(':
            stack.append(i)
        elif s == ')':
            ss_mat[i, _close(stack, '(', ')')] = 1
        elif s == '[':
            stack1.append(i)
        elif s == ']':
            ss_mat[i, _close(stack1, '[', ']')] = 1
        elif s == '{':
            stack2.append(i)
        elif s == '}':
            ss_mat[i, _close(stack2, '{', '}')] = 1
        elif s == '<':
            stack3.append(i)
        elif s == '>':
            ss_mat[i, _close(stack3, '<', '>')] = 1
        elif s.isalpha() and s.isupper():
            stack_alpha[s.lower()].append(i)
        elif s.isalpha() and s.islower():
            ss_mat[i, _close(stack_alpha[s], s.upper(), s)] = 1
        elif s in ['.', ',', '_', ':', '-']:
            continue
        else:
            raise ValueError(f'Unknown notation: {s}!')

    allstacks = stack + stack1 + stack2 + stack3
    for _, stack in stack_alpha.items():
        allstacks += stack
    if len(allstacks) > 0:
        raise ValueError('Provided dot-bracket notation is not completely matched!')

    ss_mat += ss_mat.T
    return ss_mat


def parse_ct(ct_file: Union[str, Path], length: int = None) -> np.ndarray:
    """
    Parse CT format secondary structure file to contact matrix.

    Extracted and simplified from repo/trRosettaRNA_v1.1/utils.py:parse_ct()

    Args:
        ct_file: Path to CT format file
        length: Expected sequence length (auto-detected if None)

    Returns:
        Contact matrix as numpy array with shape (L, L)
    """
    seq_ct = ''
    if length is None:
        length = int(open(ct_file).readlines()[0].split()[0])
    mat = np.zeros((length, length))

    for line in open(ct_file):
        items = line.split()
        if len(items) >= 6 and items[0].isnumeric() and items[2].isnumeric() and items[3].isnumeric() and items[4].isnumeric():
            seq_ct += items[1]
            if int(items[4]) > 0:
                mat[int(items[4]) - 1, int(items[5]) - 1] = 1
                mat[int(items[5]) - 1, int(items[4]) - 1] = 1
    return mat


def parse_secondary_structure(ss_file: Union[str, Path], ss_format: str = 'dot_bracket',
                            expected_length: int = None) -> np.ndarray:
    """
    Parse secondary structure from various formats into contact matrix.

    Args:
        ss_file: Path to secondary structure file
        ss_format: Format type ('dot_bracket', 'ct', 'spot_prob')
        expected_length: Expected sequence length for validation

    Returns:
        Contact matrix as numpy array
    """
    if ss_format == 'dot_bracket':
        # Read dot-bracket notation. A DBN file may carry a FASTA-style header
        # (">query"), a comment (";"), or a bare sequence line before the
        # structure line; those must not be mistaken for the structure itself
        # (a leading ">" would otherwise be parsed as a closing "<...>" bracket).
        with open(ss_file, 'r') as f:
            lines = f.read().strip().split('\n')

        structure_chars = set('()[]{}<>.,:_-')

        def _is_structure_line(line: str) -> bool:
            if not line or line[0] in '>;':
                return False
            if any(ch.isspace() for ch in line):
                return False
            # A pure alphabetic line is a nucleotide sequence, not a structure.
            if line.isalpha():
                return False
            return all(ch in structure_chars or ch.isalpha() for ch in line)

        structure_line = None
        for line in lines:
            candidate = line.strip()
            if _is_structure_line(candidate):
                structure_line = candidate
                break
        if not structure_line:
            # Fallback: last non-empty, non-header line.
            for line in reversed(lines):
                candidate = line.strip()
                if candidate and candidate[0] not in '>;':
                    structure_line = candidate
                    break
        if not structure_line:
            raise ValueError(f"No secondary structure line found in {ss_file}")

        ss_matrix = ss2mat(structure_line)

    elif ss_format == 'ct':
        ss_matrix = parse_ct(ss_file, length=expected_length)

    elif ss_format == 'spot_prob':
        # Load probability matrix from SPOT-RNA
        ss_matrix = np.loadtxt(ss_file)
        # Make symmetric if needed
        if (np.tril(ss_matrix) == 0).all() or (np.triu(ss_matrix) == 0).all():
            ss_matrix += ss_matrix.T
    else:
        raise ValueError(f"Unsupported secondary structure format: {ss_format}")

    # Validate dimensions if expected length is provided
    if expected_length is not None and len(ss_matrix) != expected_length:
        raise ValueError(f'Secondary structure length {len(ss_matrix)} != expected length {expected_length}')

    return ss_matrix