"""Cryptographic S-box scoring (XOR DDT / WHT, and product-group metrics).

XOR-based DDT and Walsh-Hadamard metrics run only when the flattened table has
``domain_size == 2**num_input_length`` (and WHT also requires range consistency with
``2**num_output_length``). Those XOR keys stay ``None`` when the bit-oriented path does not
apply; they are never overloaded with a different mathematical meaning.

Product-group scoring covers Cubigma-facing abelian products ``(Z/aZ) x (Z/bZ) x (Z/cZ)``:
equal-edge cubes when ``domain_size == n**3`` is inferred, or unequal factors when the caller
passes explicit ``product_group_factors=(a, b, c)``. See ``PRODUCT_GROUP_EMBEDDING`` and the
``max_modular_ddt_entry`` / ``max_character_sum_correlation`` result keys.
"""

from __future__ import annotations

import cmath
import math
from typing import Literal

SymbolEncoding = Literal["auto", "hex", "binary", "map"]
ProductGroupFactors = tuple[int, int, int]

# Flat integer index v embeds as little-endian product coordinates
# (v % a, (v // a) % b, v // (a * b)) in (Z/aZ) x (Z/bZ) x (Z/cZ).
# Equal-edge cubes use a = b = c = n (historical id name retained).
PRODUCT_GROUP_EMBEDDING = "integer_index_base_n_le"


def compute_ddt(sbox, n_bits, num_output_length: int):
    """Compute XOR-based difference distribution table for a bitwise S-box."""
    size = 2**n_bits
    # Index DDT as DDT[input_diff][output_diff]; size outputs as 2^num_output_length.
    out_size = 2**num_output_length

    ddt = [[0] * out_size for _ in range(size)]

    for x in range(size):
        y = sbox[x]
        for dx in range(size):
            x2 = x ^ dx
            y2 = sbox[x2]
            dy = y ^ y2
            ddt[dx][dy] += 1

    return ddt


def compute_walsh_hadamard(sbox, n_in, n_out):
    """Compute the Walsh-Hadamard transform for an n_in->n_out bit S-box."""
    size_in = 2**n_in
    size_out = 2**n_out

    # We only compute up to the max output observed if it's smaller
    actual_max_out = max(sbox)
    if actual_max_out < size_out - 1:
        size_out = actual_max_out + 1

    # The WHT can be large, so be mindful of performance for big n_in
    # This is a naive implementation.
    wht = {}
    for alpha in range(size_in):
        for beta in range(size_out):
            total = 0
            for x in range(size_in):
                # dot product in GF(2) for alpha, x
                ax = bin(alpha & x).count("1") % 2
                # dot product in GF(2) for beta, sbox[x]
                bs = bin(beta & sbox[x]).count("1") % 2
                # exponent
                exponent = ax ^ bs
                # (-1)^exponent is +1 if exponent=0, -1 if exponent=1
                total += 1 if exponent == 0 else -1
            wht[(alpha, beta)] = total

    return wht


def is_bent(n_in, n_out, max_corr):
    if n_in % 2 != 0:
        return False
    # the classical definition: n_out = n_in/2
    if n_out * 2 != n_in:
        return False
    # bent => max absolute WHT = 2^(n/2) (i.e. half the input bits)
    # but we used a sum from -1 to +1. The "peak" for a perfectly bent function
    # is 2^(n/2). Normalized correlation would then be 2^(n/2) / 2^n = 2^(-n/2).
    # So if max_corr (non-normalized) = 2^(n/2), that means normalized is 2^(-n/2).
    expected_non_normalized = 2 ** (n_in // 2)
    actual_non_normalized = max_corr * (2**n_in)
    return abs(actual_non_normalized - expected_non_normalized) < 1e-9


def _parse_symbol(
    symbol: str,
    encoding: SymbolEncoding,
    symbol_to_int: dict[str, int],
    next_id: list[int],
) -> int:
    """Map one table cell to an integer under the chosen encoding."""
    if encoding == "hex":
        return int(symbol, 16)
    if encoding == "binary":
        return int(symbol, 2)
    if encoding == "map":
        if symbol not in symbol_to_int:
            symbol_to_int[symbol] = next_id[0]
            next_id[0] += 1
        return symbol_to_int[symbol]

    # auto: hex, then binary, then arbitrary string map (historical default).
    try:
        return int(symbol, 16)
    except ValueError:
        try:
            return int(symbol, 2)
        except ValueError:
            if symbol not in symbol_to_int:
                symbol_to_int[symbol] = next_id[0]
                next_id[0] += 1
            return symbol_to_int[symbol]


def _cube_edge(domain_size: int) -> int | None:
    """Return n when domain_size == n**3 for an integer n >= 2; otherwise None."""
    if domain_size < 8:
        return None
    n = round(domain_size ** (1.0 / 3.0))
    if n >= 2 and n**3 == domain_size:
        return n
    return None


def _validate_factors(factors: ProductGroupFactors) -> ProductGroupFactors:
    if len(factors) != 3:
        raise ValueError(f"product_group_factors must be length 3; got {factors!r}")
    a, b, c = (int(factors[0]), int(factors[1]), int(factors[2]))
    if a < 2 or b < 2 or c < 2:
        raise ValueError(f"each product_group_factors edge must be >= 2; got {(a, b, c)}")
    return (a, b, c)


def domain_size_for_factors(factors: ProductGroupFactors) -> int:
    """Return ``a * b * c`` for product-group factors."""
    a, b, c = _validate_factors(factors)
    return a * b * c


def index_to_coords(index: int, factors: int | ProductGroupFactors) -> tuple[int, int, int]:
    """Embed flat index via little-endian product digits.

    ``factors`` may be equal-edge ``n`` or ``(a, b, c)``. Coordinates are
    ``(v % a, (v // a) % b, v // (a * b))``.
    """
    if isinstance(factors, int):
        a = b = c = factors
    else:
        a, b, c = factors
    return (index % a, (index // a) % b, index // (a * b))


def coords_to_index(coords: tuple[int, int, int], factors: int | ProductGroupFactors) -> int:
    """Inverse of :func:`index_to_coords`."""
    if isinstance(factors, int):
        a = b = factors
    else:
        a, b = factors[0], factors[1]
    c0, c1, c2 = coords
    return c0 + a * c1 + a * b * c2


def _add_coords(
    left: tuple[int, int, int],
    right: tuple[int, int, int],
    factors: ProductGroupFactors,
) -> tuple[int, int, int]:
    a, b, c = factors
    return ((left[0] + right[0]) % a, (left[1] + right[1]) % b, (left[2] + right[2]) % c)


def _sub_coords(
    left: tuple[int, int, int],
    right: tuple[int, int, int],
    factors: ProductGroupFactors,
) -> tuple[int, int, int]:
    a, b, c = factors
    return ((left[0] - right[0]) % a, (left[1] - right[1]) % b, (left[2] - right[2]) % c)


def _character_phase(gamma: tuple[int, int, int], point: tuple[int, int, int], factors: ProductGroupFactors) -> float:
    """Return the real phase ``sum_i gamma_i * point_i / factor_i`` for an additive character."""
    a, b, c = factors
    return gamma[0] * point[0] / a + gamma[1] * point[1] / b + gamma[2] * point[2] / c


def compute_modular_ddt_max(sbox: list[int], factors: int | ProductGroupFactors) -> int:
    """Max DDT entry over nonzero input differences under componentwise modular arithmetic."""
    resolved = (factors, factors, factors) if isinstance(factors, int) else _validate_factors(factors)
    domain_size = domain_size_for_factors(resolved)
    max_entry = 0
    for delta_idx in range(1, domain_size):
        delta = index_to_coords(delta_idx, resolved)
        counts = [0] * domain_size
        for x_idx in range(domain_size):
            x = index_to_coords(x_idx, resolved)
            x2_idx = coords_to_index(_add_coords(x, delta, resolved), resolved)
            y = index_to_coords(sbox[x_idx], resolved)
            y2 = index_to_coords(sbox[x2_idx], resolved)
            out_diff = _sub_coords(y2, y, resolved)
            counts[coords_to_index(out_diff, resolved)] += 1
        max_entry = max(max_entry, max(counts))
    return max_entry


def _dft_1d_inplace(column: list[complex], length: int) -> None:
    """Naive length-n DFT with primitive root ``exp(2πi / n)``."""
    original = list(column)
    for k in range(length):
        total = 0j
        for j, value in enumerate(original):
            total += value * cmath.exp(2j * math.pi * k * j / length)
        column[k] = total


def _fft3_product_group(values: list[complex], factors: ProductGroupFactors) -> list[complex]:
    """3D DFT on ``(Z/aZ) x (Z/bZ) x (Z/cZ)`` in little-endian flat order."""
    a, b, c = factors
    cube = [
        [[values[coords_to_index((c0, c1, c2), factors)] for c2 in range(c)] for c1 in range(b)] for c0 in range(a)
    ]

    for c1 in range(b):
        for c2 in range(c):
            column = [cube[c0][c1][c2] for c0 in range(a)]
            _dft_1d_inplace(column, a)
            for c0 in range(a):
                cube[c0][c1][c2] = column[c0]

    for c0 in range(a):
        for c2 in range(c):
            column = [cube[c0][c1][c2] for c1 in range(b)]
            _dft_1d_inplace(column, b)
            for c1 in range(b):
                cube[c0][c1][c2] = column[c1]

    for c0 in range(a):
        for c1 in range(b):
            column = [cube[c0][c1][c2] for c2 in range(c)]
            _dft_1d_inplace(column, c)
            for c2 in range(c):
                cube[c0][c1][c2] = column[c2]

    return [cube[c0][c1][c2] for c2 in range(c) for c1 in range(b) for c0 in range(a)]


def compute_character_sum_max_correlation(sbox: list[int], factors: int | ProductGroupFactors) -> float:
    """Max |W(α, β)| / domain_size over nontrivial additive characters of the product group.

    ``W(α, β) = sum_x χ_α(x) conj(χ_β(S(x)))`` with
    ``χ_γ(z) = exp(2πi sum_i γ_i z_i / factor_i)``.
    The trivial coefficient ``(α, β) = (0, 0)`` is excluded so the score is useful for ranking.
    """
    resolved = (factors, factors, factors) if isinstance(factors, int) else _validate_factors(factors)
    domain_size = domain_size_for_factors(resolved)
    max_abs = 0.0

    for beta_idx in range(domain_size):
        beta = index_to_coords(beta_idx, resolved)
        spatial = [
            cmath.exp(-2j * math.pi * _character_phase(beta, index_to_coords(sbox[x_idx], resolved), resolved))
            for x_idx in range(domain_size)
        ]
        spectrum = _fft3_product_group(spatial, resolved)
        for alpha_idx, value in enumerate(spectrum):
            if alpha_idx == 0 and beta_idx == 0:
                continue
            max_abs = max(max_abs, abs(value))

    return max_abs / domain_size


def evaluate_s_box(
    s_box: list[list[str]],
    num_input_length: int,
    num_output_length: int,
    num_unique_symbols: int,
    *,
    symbol_encoding: SymbolEncoding = "auto",
    product_group_factors: ProductGroupFactors | None = None,
) -> dict:
    """
    Evaluate and score an S-box based on:
      1) XOR Difference Distribution Table (DDT) & differential uniformity (``2**k`` domains)
      2) XOR Walsh-Hadamard Transform (WHT) & linear correlation (``2**k`` domains)
      3) Bent function check (if n->n/2 bits on the XOR path)
      4) Product-group modular DDT / character-sum correlation on ``(Z/aZ) x (Z/bZ) x (Z/cZ)``

    :param s_box: 2D array of output symbols. Dimensions depend on how the S-box was generated.
    :param num_input_length: bit width of the input for XOR DDT / WHT (power-of-two path).
    :param num_output_length: bit width of the output for XOR DDT / WHT (power-of-two path).
    :param num_unique_symbols: total unique symbols possible in the output alphabet
    :param symbol_encoding: how to parse cell strings -- ``"auto"`` (hex then binary then map),
        ``"hex"``, ``"binary"``, or ``"map"``. Use ``"binary"`` for DES-style tokens like
        ``"0010"`` so they are not misread as hex.
    :param product_group_factors: optional explicit ``(a, b, c)`` for product-group scoring.
        Required for unequal mixed alphabets (factors cannot be recovered from domain size alone).
        When omitted, equal-edge cubes are still inferred from ``domain_size == n**3``.
    :return: A dictionary of evaluation metrics. XOR keys ``max_ddt_entry`` /
        ``max_linear_correlation`` are ``None`` when the bit-oriented model does not apply.
        Product-group keys require ``num_unique_symbols == domain_size`` and outputs in range.
        Embedding id is ``PRODUCT_GROUP_EMBEDDING``.
    """

    # -------------------------------------------------------------------------
    # 1. Flatten the S-box into a single list sbox_list, where
    #    sbox_list[x] = integer output for input x.
    #
    #    We'll assume the 2D array is row-major so that:
    #       input = row * (number_of_columns) + column
    #    is the index of that output.
    #
    #    If your S-box is arranged differently (like DES), you may need to
    #    adapt the flattening logic accordingly.
    # -------------------------------------------------------------------------
    flat_sbox = []
    row_count = len(s_box)
    col_count = len(s_box[0])

    # A dictionary to store 'seen_symbol -> assigned_int'
    symbol_to_int: dict[str, int] = {}
    next_id = [0]

    for row in range(row_count):
        for col in range(col_count):
            symbol = s_box[row][col]
            value = _parse_symbol(symbol, symbol_encoding, symbol_to_int, next_id)
            flat_sbox.append(value)

    domain_size = row_count * col_count  # total number of inputs found
    sbox_list = flat_sbox

    # Quick check: does domain_size match 2^(num_input_length)?
    # This is the standard assumption for an n-bit S-box.
    expected_domain_size = 2**num_input_length
    domain_consistency = domain_size == expected_domain_size

    # Also figure out the largest integer in sbox_list to gauge the range
    max_output_value = max(sbox_list) if sbox_list else 0
    # Potential range size is max_output_value+1, but let's see if it is 2^(num_output_length)
    expected_range_size = 2**num_output_length
    range_consistency = max_output_value < expected_range_size

    # -------------------------------------------------------------------------
    # 2. Compute the Difference Distribution Table (DDT)
    #    We'll only do standard XOR-based DDT if domain_size == 2^num_input_length.
    # -------------------------------------------------------------------------
    ddt = None
    max_ddt_entry = 0
    if domain_consistency:
        ddt = compute_ddt(sbox_list, num_input_length, num_output_length)
        # For differential uniformity, we often look at the max count
        # of nonzero input difference dx != 0.
        max_ddt_entry = max(
            ddt[dx][dy]
            for dx in range(1, len(ddt))
            for dy in range(len(ddt[dx]))  # skip dx=0 in some definitions
        )
    else:
        # Non-power-of-two domains: skip XOR DDT rather than inventing a model.
        pass

    # -------------------------------------------------------------------------
    # 3. Compute the Walsh-Hadamard Transform (WHT) to measure linear correlation
    #
    #    W(α, β) = sum over x of (-1)^( <α,x> XOR <β,S(x)> ).
    #    For each α in [0..(2^n-1)], β in [0..(2^m-1)].
    #
    #    The largest absolute value (in magnitude) corresponds to the "worst-case"
    #    linear approximation. Normalized by domain_size, that is your max correlation.
    # -------------------------------------------------------------------------
    wht = None
    max_linear_correlation = None
    if domain_consistency and range_consistency:
        wht = compute_walsh_hadamard(sbox_list, num_input_length, num_output_length)
        # max absolute correlation:
        max_correlation = max(abs(v) for v in wht.values()) if wht else 0
        # Normalized by the domain size:
        max_linear_correlation = max_correlation / (2**num_input_length)
    else:
        # Not well-defined if input or output domain isn't a standard 2^n
        pass

    # -------------------------------------------------------------------------
    # 4. Bent function check
    #
    #    A function f : {0,1}^n -> {0,1}^{m} is "bent" in the classical sense only if:
    #       - n is even
    #       - m = n/2
    #       - The Walsh spectrum is flat (all nonzero freq have magnitude 2^(n/2)).
    #
    #    We do a simple check: if (n, m) fits that pattern and the maximum correlation
    #    has absolute value = 2^(n/2), then it is bent. (For multi-bit output, the concept
    #    typically references each coordinate function. But here is a simplified approach.)
    # -------------------------------------------------------------------------
    bent_flag = False
    if max_linear_correlation is not None:
        bent_flag = is_bent(num_input_length, num_output_length, max_linear_correlation)

    # -------------------------------------------------------------------------
    # 5. Product-group metrics over (Z/aZ) x (Z/bZ) x (Z/cZ).
    #    Explicit factors win; otherwise infer equal-edge n from domain_size == n**3.
    # -------------------------------------------------------------------------
    cube_edge = None
    max_modular_ddt_entry = None
    max_character_sum_correlation = None
    product_group_embedding = None
    resolved_factors: ProductGroupFactors | None = None

    if product_group_factors is not None:
        resolved_factors = _validate_factors(product_group_factors)
    else:
        inferred_edge = _cube_edge(domain_size)
        if inferred_edge is not None:
            resolved_factors = (inferred_edge, inferred_edge, inferred_edge)

    # Require num_unique_symbols == domain_size so bit-oriented tables whose width is only
    # accidentally a cube (e.g. DES domain 64 = 4**3 with a 16-symbol range) stay on XOR only.
    if (
        resolved_factors is not None
        and domain_size == domain_size_for_factors(resolved_factors)
        and num_unique_symbols == domain_size
        and all(0 <= value < domain_size for value in sbox_list)
    ):
        a, b, c = resolved_factors
        cube_edge = a if a == b == c else None
        product_group_embedding = PRODUCT_GROUP_EMBEDDING
        max_modular_ddt_entry = compute_modular_ddt_max(sbox_list, resolved_factors)
        max_character_sum_correlation = compute_character_sum_max_correlation(sbox_list, resolved_factors)
    else:
        resolved_factors = None

    # 6. Synthesize
    results = {
        "domain_size": domain_size,
        "expected_domain_size": expected_domain_size,
        "domain_consistency": domain_consistency,
        "range_consistency": range_consistency,
        "max_ddt_entry": max_ddt_entry if ddt else None,
        "max_linear_correlation": max_linear_correlation,
        "is_bent": bent_flag,
        "cube_edge": cube_edge,
        "product_group_factors": resolved_factors,
        "product_group_embedding": product_group_embedding,
        "max_modular_ddt_entry": max_modular_ddt_entry,
        "max_character_sum_correlation": max_character_sum_correlation,
    }

    return results
