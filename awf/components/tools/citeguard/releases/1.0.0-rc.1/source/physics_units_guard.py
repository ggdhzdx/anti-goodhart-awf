#!/usr/bin/env python3
"""CODATA-anchored physical plausibility bands and GUM vs. Monte Carlo uncertainty guard.

Provides two core verification capabilities for scientific computing outputs:
1. ``check_physical_plausibility``: evaluates SI physical quantities against
   CODATA-anchored order-of-magnitude bands and dimensionless transport regimes
   (Reynolds, Peclet, Knudsen), returning structured PASS/WARN/FAIL verdicts.
2. ``propagate_gum_vs_mc``: propagates correlated input uncertainties through
   an arbitrary scalar model via BOTH first-order JCGM 100 GUM (central
   finite-difference Jacobian + full covariance matrix ``J @ Cov @ J.T``) and
   JCGM 101 correlated Cholesky Monte Carlo, flagging nonlinear regimes where
   linear GUM diverges from Monte Carlo beyond ``linearity_tol``.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import sys
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
from scipy import constants as scipy_constants

# ---------------------------------------------------------------------------
# CODATA fundamental constants (runtime-read from scipy.constants)
# ---------------------------------------------------------------------------
K_BOLTZMANN_J_PER_K: float = float(scipy_constants.k)
N_AVOGADRO_PER_MOL: float = float(scipy_constants.N_A)
R_GAS_J_PER_MOL_K: float = float(scipy_constants.R)
EV_TO_JOULE: float = float(scipy_constants.eV)
ANGSTROM_TO_METER: float = float(scipy_constants.angstrom)
H_PLANCK_J_S: float = float(scipy_constants.h)
C_LIGHT_M_PER_S: float = float(scipy_constants.c)
BOHR_RADIUS_M: float = float(scipy_constants.physical_constants["Bohr radius"][0])
HARTREE_TO_JOULE: float = float(scipy_constants.physical_constants["Hartree energy"][0])
KB_EV_PER_K: float = K_BOLTZMANN_J_PER_K / EV_TO_JOULE
KCAL_PER_MOL_TO_J_PER_MOL: float = float(scipy_constants.calorie) * 1000.0
KJ_PER_MOL_TO_J_PER_MOL: float = 1000.0
G_CM3_TO_KG_M3: float = 1000.0
J_PER_MOL_PER_EV: float = EV_TO_JOULE * N_AVOGADRO_PER_MOL
J_PER_MOL_PER_HARTREE: float = HARTREE_TO_JOULE * N_AVOGADRO_PER_MOL
REF_ROOM_TEMP_K: float = 298.15
RT_ROOM_J_PER_MOL: float = R_GAS_J_PER_MOL_K * REF_ROOM_TEMP_K

# ---------------------------------------------------------------------------
# Plausibility band numeric anchors (all named constants, zero magic literals)
# ---------------------------------------------------------------------------
BOND_HARD_MIN_BOHR: float = 0.5
BOND_TYPICAL_MIN_BOHR: float = 1.2
BOND_TYPICAL_MAX_BOHR: float = 7.0
BOND_HARD_MAX_BOHR: float = 12.0

BARRIER_HARD_MIN_J_PER_MOL: float = 0.0
BARRIER_TYPICAL_MIN_J_PER_MOL: float = RT_ROOM_J_PER_MOL
BARRIER_TYPICAL_MAX_EV: float = 4.0
BARRIER_HARD_MAX_HARTREE: float = 1.0

WORK_FUNC_HARD_MIN_EV: float = 0.5
WORK_FUNC_TYPICAL_MIN_EV: float = 1.5
WORK_FUNC_TYPICAL_MAX_EV: float = 7.0
WORK_FUNC_HARD_MAX_EV: float = 12.0

ADS_HARD_MIN_HARTREE: float = -1.0
ADS_TYPICAL_MIN_EV: float = -10.0
ADS_TYPICAL_MAX_EV: float = 2.0
ADS_HARD_MAX_EV: float = 10.0

TEMP_CHEM_HARD_MIN_K: float = 1.0e-6
TEMP_CHEM_TYPICAL_MIN_K: float = 1.0
TEMP_CHEM_TYPICAL_MAX_K: float = 5000.0
TEMP_CHEM_HARD_MAX_K: float = 1.0e6

TEMP_BIO_HARD_MIN_K: float = 200.0
TEMP_BIO_TYPICAL_MIN_K: float = 268.0
TEMP_BIO_TYPICAL_MAX_K: float = 395.0
TEMP_BIO_HARD_MAX_K: float = 450.0

TEMP_PHYS_HARD_MIN_K: float = 1.0e-12
TEMP_PHYS_TYPICAL_MIN_K: float = 1.0e-3
TEMP_PHYS_TYPICAL_MAX_K: float = 1.0e4
TEMP_PHYS_HARD_MAX_K: float = 1.0e9

DENSITY_CHEM_HARD_MIN_KG_M3: float = 1.0e-12
DENSITY_CHEM_TYPICAL_MIN_KG_M3: float = 0.05
DENSITY_CHEM_TYPICAL_MAX_KG_M3: float = 23000.0
DENSITY_CHEM_HARD_MAX_KG_M3: float = 30000.0

DENSITY_CONDENSED_HARD_MIN_KG_M3: float = 1.0
DENSITY_CONDENSED_TYPICAL_MIN_KG_M3: float = 500.0

DENSITY_BIO_HARD_MIN_KG_M3: float = 500.0
DENSITY_BIO_TYPICAL_MIN_KG_M3: float = 900.0
DENSITY_BIO_TYPICAL_MAX_KG_M3: float = 1600.0
DENSITY_BIO_HARD_MAX_KG_M3: float = 2500.0

# Dimensionless number regime thresholds
RE_STOKES_UPPER: float = 1.0
RE_LAMINAR_UPPER: float = 2300.0
RE_TRANSITIONAL_UPPER: float = 4000.0
RE_MICROFLUIDICS_HARD_MAX: float = 1.0e5
RE_TURBULENT_TYPICAL_MAX: float = 1.0e9
RE_HARD_MAX: float = 1.0e12

PE_DIFFUSION_UPPER: float = 0.1
PE_MIXED_UPPER: float = 10.0
PE_TYPICAL_MAX: float = 1.0e9
PE_HARD_MAX: float = 1.0e12

KN_CONTINUUM_UPPER: float = 0.01
KN_SLIP_UPPER: float = 0.1
KN_TRANSITIONAL_UPPER: float = 10.0
KN_TYPICAL_MAX: float = 1.0e9
KN_HARD_MAX: float = 1.0e12

# Numerical parameters for GUM & Monte Carlo propagation
DEFAULT_MC_SAMPLES: int = 20000
MIN_MC_SAMPLES: int = 100
DEFAULT_RANDOM_SEED: int = 42
DEFAULT_LINEARITY_TOL: float = 0.05
FD_REL_STEP: float = 1.0e-6
FD_ABS_FLOOR: float = 1.0e-12
MATRIX_SYMMETRY_TOL: float = 1.0e-10
DIAG_UNIT_TOL: float = 1.0e-10
PSD_EIG_TOL: float = -1.0e-10
CHOLESKY_STRICT_PD_TOL: float = 1.0e-12
VAR_NEG_ROUND_TOL: float = 1.0e-24
ZERO_STD_TOL: float = 1.0e-30
VEC_MATCH_REL_TOL: float = 1.0e-10
CI95_LOW_QUANTILE: float = 0.025
CI95_HIGH_QUANTILE: float = 0.975
Z_SCORE_95: float = 1.959963984540054
SKEW_POWER: float = 3.0
CLI_EXIT_FAIL: int = 2


@dataclass(frozen=True)
class PlausibilityBand:
    """CODATA-anchored plausibility bounds for a physical quantity in SI units."""

    canonical_name: str
    si_unit: str
    domain: str
    hard_min: float
    typical_min: float
    typical_max: float
    hard_max: float
    codata_anchor: str
    physical_note: str
    display_unit: str
    display_scale: float


@dataclass(frozen=True)
class RegimeThreshold:
    """Upper-bounded regime bin for a dimensionless transport group."""

    upper_bound: float
    regime_name: str
    interpretation: str


# ---------------------------------------------------------------------------
# Plausibility band definitions (domain-indexed, CODATA-anchored)
# ---------------------------------------------------------------------------
_QUANTITY_ALIASES: Dict[str, str] = {
    "bond_length": "bond_length",
    "bond_length_m": "bond_length",
    "covalent_bond_length": "bond_length",
    "activation_barrier": "activation_barrier",
    "activation_energy": "activation_barrier",
    "ea": "activation_barrier",
    "barrier": "activation_barrier",
    "activation_barrier_j": "activation_barrier_j",
    "work_function": "work_function",
    "phi": "work_function",
    "adsorption_energy": "adsorption_energy",
    "e_ads": "adsorption_energy",
    "adsorption_energy_molar": "adsorption_energy_molar",
    "temperature": "temperature",
    "temp": "temperature",
    "density": "density",
    "rho": "density",
    "reynolds": "reynolds",
    "re": "reynolds",
    "peclet": "peclet",
    "pe": "peclet",
    "knudsen": "knudsen",
    "kn": "knudsen",
}

_UNIT_CONVERSIONS_TO_SI: Dict[str, float] = {
    "si": 1.0,
    "m": 1.0,
    "angstrom": ANGSTROM_TO_METER,
    "a": ANGSTROM_TO_METER,
    "nm": 1.0e-9,
    "pm": 1.0e-12,
    "bohr": BOHR_RADIUS_M,
    "j": 1.0,
    "ev": EV_TO_JOULE,
    "hartree": HARTREE_TO_JOULE,
    "j/mol": 1.0,
    "kj/mol": KJ_PER_MOL_TO_J_PER_MOL,
    "kcal/mol": KCAL_PER_MOL_TO_J_PER_MOL,
    "ev/mol": J_PER_MOL_PER_EV,
    "k": 1.0,
    "kg/m3": 1.0,
    "g/cm3": 1000.0,
    "dimensionless": 1.0,
}

_REYNOLDS_REGIMES: Tuple[RegimeThreshold, ...] = (
    RegimeThreshold(RE_STOKES_UPPER, "creeping_stokes_flow", "Viscous forces dominate; inertia negligible."),
    RegimeThreshold(RE_LAMINAR_UPPER, "laminar", "Smooth layered viscous flow; no turbulence closure needed."),
    RegimeThreshold(RE_TRANSITIONAL_UPPER, "transitional", "Intermittent laminar-to-turbulent transition zone."),
    RegimeThreshold(RE_TURBULENT_TYPICAL_MAX, "turbulent", "Inertia-dominated turbulent transport."),
    RegimeThreshold(RE_HARD_MAX, "extreme_turbulent", "Extreme Reynolds regime; verify characteristic length/velocity."),
)

_PECLET_REGIMES: Tuple[RegimeThreshold, ...] = (
    RegimeThreshold(PE_DIFFUSION_UPPER, "diffusion_dominated", "Molecular diffusion dominates over advection."),
    RegimeThreshold(PE_MIXED_UPPER, "mixed_advection_diffusion", "Advection and diffusion compete on comparable scales."),
    RegimeThreshold(PE_TYPICAL_MAX, "advection_dominated", "Bulk advection dominates; thin boundary/diffusion layers."),
    RegimeThreshold(PE_HARD_MAX, "extreme_advection", "Extreme Peclet regime; check numerical dispersion/grid Peclet."),
)

_KNUDSEN_REGIMES: Tuple[RegimeThreshold, ...] = (
    RegimeThreshold(KN_CONTINUUM_UPPER, "continuum", "Continuum Navier-Stokes with no-slip boundary valid."),
    RegimeThreshold(KN_SLIP_UPPER, "slip_flow", "Rarefied slip-flow regime; velocity slip and thermal jump required."),
    RegimeThreshold(KN_TRANSITIONAL_UPPER, "transitional_rarefied", "Continuum breakdown; Boltzmann or DSMC solver required."),
    RegimeThreshold(KN_TYPICAL_MAX, "free_molecular", "Collisionless ballistic transport dominates."),
    RegimeThreshold(KN_HARD_MAX, "ultra_rarefied", "Ultra-high-vacuum ballistic limit."),
)


def _build_molecular_and_energy_bands() -> List[PlausibilityBand]:
    """Build CODATA-anchored bond length, barrier, work function, and adsorption bands."""
    return [
        PlausibilityBand(
            "bond_length", "m", "chemistry",
            BOND_HARD_MIN_BOHR * BOHR_RADIUS_M, BOND_TYPICAL_MIN_BOHR * BOHR_RADIUS_M,
            BOND_TYPICAL_MAX_BOHR * BOHR_RADIUS_M, BOND_HARD_MAX_BOHR * BOHR_RADIUS_M,
            f"Bohr radius a0 = {BOHR_RADIUS_M:.6e} m (0.529177 A)",
            "Chemical bond lengths span ~0.74 A (H2) to ~3.7 A (weak coordination/H-bond).",
            "A", 1.0 / ANGSTROM_TO_METER,
        ),
        PlausibilityBand(
            "activation_barrier", "J/mol", "chemistry",
            BARRIER_HARD_MIN_J_PER_MOL, BARRIER_TYPICAL_MIN_J_PER_MOL,
            BARRIER_TYPICAL_MAX_EV * J_PER_MOL_PER_EV, BARRIER_HARD_MAX_HARTREE * J_PER_MOL_PER_HARTREE,
            f"RT(298.15 K) = {RT_ROOM_J_PER_MOL:.2f} J/mol; 1 eV*NA = {J_PER_MOL_PER_EV:.2f} J/mol",
            "Elementary thermal activation barriers span ~RT to ~4 eV (386 kJ/mol).",
            "kJ/mol", 1.0 / KJ_PER_MOL_TO_J_PER_MOL,
        ),
        PlausibilityBand(
            "activation_barrier_j", "J", "chemistry",
            BARRIER_HARD_MIN_J_PER_MOL, K_BOLTZMANN_J_PER_K * REF_ROOM_TEMP_K,
            BARRIER_TYPICAL_MAX_EV * EV_TO_JOULE, BARRIER_HARD_MAX_HARTREE * HARTREE_TO_JOULE,
            f"k_B*T(298.15 K) = {K_BOLTZMANN_J_PER_K * REF_ROOM_TEMP_K:.4e} J; 1 eV = {EV_TO_JOULE:.6e} J",
            "Single-event activation barrier in Joules (~0.026 eV to ~4 eV).",
            "eV", 1.0 / EV_TO_JOULE,
        ),
        PlausibilityBand(
            "work_function", "J", "chemistry",
            WORK_FUNC_HARD_MIN_EV * EV_TO_JOULE, WORK_FUNC_TYPICAL_MIN_EV * EV_TO_JOULE,
            WORK_FUNC_TYPICAL_MAX_EV * EV_TO_JOULE, WORK_FUNC_HARD_MAX_EV * EV_TO_JOULE,
            f"Elementary charge e = {EV_TO_JOULE:.6e} J/eV",
            "Solid/SAM work functions span ~1.9 eV (Cs) to ~6.8 eV (oxides/Pt/modified electrodes).",
            "eV", 1.0 / EV_TO_JOULE,
        ),
        PlausibilityBand(
            "adsorption_energy", "J", "chemistry",
            ADS_HARD_MIN_HARTREE * HARTREE_TO_JOULE, ADS_TYPICAL_MIN_EV * EV_TO_JOULE,
            ADS_TYPICAL_MAX_EV * EV_TO_JOULE, ADS_HARD_MAX_EV * EV_TO_JOULE,
            f"1 eV = {EV_TO_JOULE:.6e} J; 1 Eh = {HARTREE_TO_JOULE:.6e} J",
            "Surface adsorption energies span physisorption (-0.05 eV) to strong chemisorption (-10 eV).",
            "eV", 1.0 / EV_TO_JOULE,
        ),
        PlausibilityBand(
            "adsorption_energy_molar", "J/mol", "chemistry",
            ADS_HARD_MIN_HARTREE * J_PER_MOL_PER_HARTREE, ADS_TYPICAL_MIN_EV * J_PER_MOL_PER_EV,
            ADS_TYPICAL_MAX_EV * J_PER_MOL_PER_EV, ADS_HARD_MAX_EV * J_PER_MOL_PER_EV,
            f"1 eV*NA = {J_PER_MOL_PER_EV:.2f} J/mol; 1 Eh*NA = {J_PER_MOL_PER_HARTREE:.2f} J/mol",
            "Molar adsorption enthalpy/energy in J/mol.",
            "kJ/mol", 1.0 / KJ_PER_MOL_TO_J_PER_MOL,
        ),
    ]


def _build_thermophysical_and_regime_bands() -> List[PlausibilityBand]:
    """Build temperature, density, and dimensionless transport regime bands."""
    return [
        PlausibilityBand(
            "temperature", "K", "chemistry",
            TEMP_CHEM_HARD_MIN_K, TEMP_CHEM_TYPICAL_MIN_K, TEMP_CHEM_TYPICAL_MAX_K, TEMP_CHEM_HARD_MAX_K,
            f"Boltzmann constant k_B = {K_BOLTZMANN_J_PER_K:.6e} J/K; absolute zero T > 0 K",
            "Chemical/catalytic temperatures span cryogenic (1 K) to combustion/refractory (5000 K).",
            "K", 1.0,
        ),
        PlausibilityBand(
            "temperature", "K", "biology",
            TEMP_BIO_HARD_MIN_K, TEMP_BIO_TYPICAL_MIN_K, TEMP_BIO_TYPICAL_MAX_K, TEMP_BIO_HARD_MAX_K,
            f"Boltzmann constant k_B = {K_BOLTZMANN_J_PER_K:.6e} J/K; aqueous biophysics",
            "Viable biological temperatures span ~268 K to ~395 K (hyperthermophiles).",
            "K", 1.0,
        ),
        PlausibilityBand(
            "temperature", "K", "physics",
            TEMP_PHYS_HARD_MIN_K, TEMP_PHYS_TYPICAL_MIN_K, TEMP_PHYS_TYPICAL_MAX_K, TEMP_PHYS_HARD_MAX_K,
            f"Boltzmann constant k_B = {K_BOLTZMANN_J_PER_K:.6e} J/K",
            "Condensed-matter and laboratory physics temperatures.",
            "K", 1.0,
        ),
        PlausibilityBand(
            "density", "kg/m^3", "chemistry",
            DENSITY_CHEM_HARD_MIN_KG_M3, DENSITY_CHEM_TYPICAL_MIN_KG_M3,
            DENSITY_CHEM_TYPICAL_MAX_KG_M3, DENSITY_CHEM_HARD_MAX_KG_M3,
            f"Avogadro constant NA = {N_AVOGADRO_PER_MOL:.6e} mol^-1; Os = 22590 kg/m^3",
            "Chemical gases (H2 ~0.09 kg/m^3) through densest ambient element Os (22590 kg/m^3).",
            "g/cm^3", 1.0 / G_CM3_TO_KG_M3,
        ),
        PlausibilityBand(
            "density", "kg/m^3", "materials",
            DENSITY_CONDENSED_HARD_MIN_KG_M3, DENSITY_CONDENSED_TYPICAL_MIN_KG_M3,
            DENSITY_CHEM_TYPICAL_MAX_KG_M3, DENSITY_CHEM_HARD_MAX_KG_M3,
            f"Avogadro constant NA = {N_AVOGADRO_PER_MOL:.6e} mol^-1; Li 534 to Os 22590 kg/m^3",
            "Condensed solids/liquids from aerogels/Li through heavy transition metals.",
            "g/cm^3", 1.0 / G_CM3_TO_KG_M3,
        ),
        PlausibilityBand(
            "density", "kg/m^3", "biology",
            DENSITY_BIO_HARD_MIN_KG_M3, DENSITY_BIO_TYPICAL_MIN_KG_M3,
            DENSITY_BIO_TYPICAL_MAX_KG_M3, DENSITY_BIO_HARD_MAX_KG_M3,
            "Aqueous biological media anchored to liquid water (~1000 kg/m^3)",
            "Lipids (~900 kg/m^3) through proteins/nucleic acids (~1400-1600 kg/m^3).",
            "g/cm^3", 1.0 / G_CM3_TO_KG_M3,
        ),
        PlausibilityBand(
            "reynolds", "1", "chemistry",
            0.0, 0.0, RE_TURBULENT_TYPICAL_MAX, RE_HARD_MAX,
            "Dimensionless inertial-to-viscous ratio Re = rho * u * L / mu",
            "Non-negative Reynolds number; laminar < 2300, transitional 2300-4000, turbulent >= 4000.",
            "dimensionless", 1.0,
        ),
        PlausibilityBand(
            "reynolds", "1", "microfluidics",
            0.0, 0.0, RE_LAMINAR_UPPER, RE_MICROFLUIDICS_HARD_MAX,
            "Microchannel inertial-to-viscous ratio Re = rho * u * L / mu",
            "Microfluidic capillaries operate in Stokes/laminar regimes (Re < 2300).",
            "dimensionless", 1.0,
        ),
        PlausibilityBand(
            "peclet", "1", "chemistry",
            0.0, 0.0, PE_TYPICAL_MAX, PE_HARD_MAX,
            "Dimensionless advection-to-diffusion ratio Pe = u * L / D",
            "Pe < 0.1 diffusion-dominated; 0.1-10 mixed; > 10 advection-dominated.",
            "dimensionless", 1.0,
        ),
        PlausibilityBand(
            "knudsen", "1", "chemistry",
            0.0, 0.0, KN_TYPICAL_MAX, KN_HARD_MAX,
            f"Dimensionless mean-free-path ratio Kn = lambda / L (k_B = {K_BOLTZMANN_J_PER_K:.4e} J/K)",
            "Kn < 0.01 continuum; 0.01-0.1 slip; 0.1-10 transitional; >= 10 free molecular.",
            "dimensionless", 1.0,
        ),
    ]


def _build_band_catalog() -> Dict[Tuple[str, str], PlausibilityBand]:
    """Construct domain-aware CODATA-anchored SI plausibility bands."""
    bands = _build_molecular_and_energy_bands() + _build_thermophysical_and_regime_bands()
    return {(b.canonical_name, b.domain): b for b in bands}


_BAND_CATALOG: Dict[Tuple[str, str], PlausibilityBand] = _build_band_catalog()

_REGIME_TABLES: Dict[str, Tuple[RegimeThreshold, ...]] = {
    "reynolds": _REYNOLDS_REGIMES,
    "peclet": _PECLET_REGIMES,
    "knudsen": _KNUDSEN_REGIMES,
}


def convert_to_si(value: float, unit: str) -> float:
    """Convert a scalar value from a supported common chemistry/physics unit into SI."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"Value must be a real number, got {type(value).__name__}")
    val_f = float(value)
    if not math.isfinite(val_f):
        raise ValueError(f"Non-finite input value: {val_f}")
    key = unit.strip().lower()
    if key not in _UNIT_CONVERSIONS_TO_SI:
        supported = ", ".join(sorted(_UNIT_CONVERSIONS_TO_SI))
        raise ValueError(f"Unsupported unit {unit!r}. Supported: {supported}")
    return val_f * _UNIT_CONVERSIONS_TO_SI[key]


def _classify_dimensionless_regime(canonical_name: str, value: float) -> Optional[Dict[str, str]]:
    """Classify Reynolds, Peclet, or Knudsen numbers into canonical physical regimes."""
    if canonical_name not in _REGIME_TABLES:
        return None
    if not math.isfinite(value) or value < 0.0:
        return {
            "regime": "invalid_negative_or_nonfinite",
            "interpretation": "Dimensionless transport number must be finite and non-negative.",
        }
    thresholds = _REGIME_TABLES[canonical_name]
    for entry in thresholds:
        if value < entry.upper_bound:
            return {"regime": entry.regime_name, "interpretation": entry.interpretation}
    return {
        "regime": "above_physical_ceiling",
        "interpretation": f"Value {value:.4e} exceeds upper regime ceiling {thresholds[-1].upper_bound:.4e}.",
    }


def _resolve_band(quantity_name: str, domain: str) -> PlausibilityBand:
    """Resolve canonical quantity name and domain-specific CODATA plausibility band."""
    q_key = quantity_name.strip().lower().replace("-", "_").replace(" ", "_")
    if q_key not in _QUANTITY_ALIASES:
        supported = sorted(set(_QUANTITY_ALIASES.values()))
        raise ValueError(f"Unknown physical quantity {quantity_name!r}. Supported: {supported}")
    canonical = _QUANTITY_ALIASES[q_key]
    dom_key = domain.strip().lower().replace("-", "_").replace(" ", "_")
    if (canonical, dom_key) in _BAND_CATALOG:
        return _BAND_CATALOG[(canonical, dom_key)]
    if (canonical, "chemistry") in _BAND_CATALOG:
        return _BAND_CATALOG[(canonical, "chemistry")]
    raise ValueError(f"No plausibility band registered for ({canonical!r}, {dom_key!r})")


def check_physical_plausibility(
    quantity_name: str,
    value_si: float,
    domain: str = "chemistry",
) -> Dict[str, Any]:
    """Check whether an SI physical quantity falls inside CODATA-anchored plausibility bands.

    Returns a structured dict with ``status`` in ``{"PASS", "WARN", "FAIL"}``,
    ``reason``, CODATA anchor metadata, display-unit conversion, and (for
    Reynolds/Peclet/Knudsen) the dimensionless transport ``regime``.
    """
    band = _resolve_band(quantity_name, domain)
    if isinstance(value_si, bool) or not isinstance(value_si, (int, float)):
        raise ValueError(f"value_si must be numeric, got {type(value_si).__name__}")
    val = float(value_si)

    if not math.isfinite(val):
        return {
            "status": "FAIL",
            "quantity": band.canonical_name,
            "requested_domain": domain,
            "applied_domain": band.domain,
            "value_si": val,
            "si_unit": band.si_unit,
            "value_display": val,
            "display_unit": band.display_unit,
            "codata_anchor": band.codata_anchor,
            "regime": None,
            "reason": f"Non-finite value ({val}) for {band.canonical_name} is physically invalid.",
        }

    val_display = val * band.display_scale
    regime_info = _classify_dimensionless_regime(band.canonical_name, val)

    if val < band.hard_min:
        status = "FAIL"
        reason = (
            f"{band.canonical_name} = {val:.6g} {band.si_unit} "
            f"({val_display:.6g} {band.display_unit}) lies below hard physical lower bound "
            f"{band.hard_min:.6g} {band.si_unit} ({band.hard_min * band.display_scale:.6g} {band.display_unit}). "
            f"{band.physical_note}"
        )
    elif val > band.hard_max:
        status = "FAIL"
        reason = (
            f"{band.canonical_name} = {val:.6g} {band.si_unit} "
            f"({val_display:.6g} {band.display_unit}) exceeds hard physical upper bound "
            f"{band.hard_max:.6g} {band.si_unit} ({band.hard_max * band.display_scale:.6g} {band.display_unit}). "
            f"{band.physical_note}"
        )
    elif val < band.typical_min:
        status = "WARN"
        reason = (
            f"{band.canonical_name} = {val:.6g} {band.si_unit} "
            f"({val_display:.6g} {band.display_unit}) is physically reachable but below typical {band.domain} range "
            f"[{band.typical_min:.6g}, {band.typical_max:.6g}] {band.si_unit}. Verify units/conditions."
        )
    elif val > band.typical_max:
        status = "WARN"
        reason = (
            f"{band.canonical_name} = {val:.6g} {band.si_unit} "
            f"({val_display:.6g} {band.display_unit}) is physically reachable but above typical {band.domain} range "
            f"[{band.typical_min:.6g}, {band.typical_max:.6g}] {band.si_unit}. Verify units/regime."
        )
    else:
        status = "PASS"
        reason = (
            f"{band.canonical_name} = {val:.6g} {band.si_unit} "
            f"({val_display:.6g} {band.display_unit}) is within typical CODATA-anchored {band.domain} band "
            f"[{band.typical_min:.6g}, {band.typical_max:.6g}] {band.si_unit}."
        )
        if regime_info is not None:
            reason = f"{reason} Regime: {regime_info['regime']} ({regime_info['interpretation']})"

    return {
        "status": status,
        "quantity": band.canonical_name,
        "requested_domain": domain,
        "applied_domain": band.domain,
        "value_si": val,
        "si_unit": band.si_unit,
        "value_display": val_display,
        "display_unit": band.display_unit,
        "bounds_si": {
            "hard_min": band.hard_min,
            "typical_min": band.typical_min,
            "typical_max": band.typical_max,
            "hard_max": band.hard_max,
        },
        "codata_anchor": band.codata_anchor,
        "regime": regime_info,
        "reason": reason,
    }


# ---------------------------------------------------------------------------
# Dual-track GUM (JCGM 100) vs Correlated Monte Carlo (JCGM 101) propagation
# ---------------------------------------------------------------------------
def _validate_uncertainty_inputs(
    means: Sequence[float],
    stds: Sequence[float],
    corr_matrix: Optional[Sequence[Sequence[float]]],
    n_samples: int,
    linearity_tol: float,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Validate means, standard deviations, correlation matrix, and sampling parameters."""
    mean_arr = np.asarray(means, dtype=np.float64)
    std_arr = np.asarray(stds, dtype=np.float64)
    if mean_arr.ndim != 1 or std_arr.ndim != 1:
        raise ValueError("means and stds must be 1D sequences")
    if mean_arr.size == 0 or mean_arr.size != std_arr.size:
        raise ValueError("means and stds must be non-empty and have identical length")
    if not (np.all(np.isfinite(mean_arr)) and np.all(np.isfinite(std_arr))):
        raise ValueError("means and stds must contain only finite numbers")
    if np.any(std_arr < 0.0):
        raise ValueError("Standard deviations must be non-negative")
    if isinstance(n_samples, bool) or not isinstance(n_samples, int) or n_samples < MIN_MC_SAMPLES:
        raise ValueError(f"n_samples must be an integer >= {MIN_MC_SAMPLES}")
    if not math.isfinite(float(linearity_tol)) or float(linearity_tol) <= 0.0:
        raise ValueError("linearity_tol must be finite and strictly positive")

    dim = int(mean_arr.size)
    if corr_matrix is None:
        corr = np.eye(dim, dtype=np.float64)
    else:
        corr = np.asarray(corr_matrix, dtype=np.float64)
        if corr.shape != (dim, dim):
            raise ValueError(f"corr_matrix must have shape ({dim}, {dim}), got {corr.shape}")
        if not np.all(np.isfinite(corr)):
            raise ValueError("corr_matrix must contain only finite numbers")
        if float(np.max(np.abs(corr - corr.T))) > MATRIX_SYMMETRY_TOL:
            raise ValueError("corr_matrix must be symmetric")
        if float(np.max(np.abs(np.diag(corr) - 1.0))) > DIAG_UNIT_TOL:
            raise ValueError("corr_matrix diagonal entries must equal 1.0")
        if float(np.max(np.abs(corr))) > 1.0 + DIAG_UNIT_TOL:
            raise ValueError("corr_matrix entries must lie in [-1.0, 1.0]")
        corr = 0.5 * (corr + corr.T)
        eigvals = np.linalg.eigvalsh(corr)
        if float(np.min(eigvals)) < PSD_EIG_TOL:
            raise ValueError(
                f"corr_matrix is not positive semi-definite (min eigenvalue = {float(np.min(eigvals)):.4e})"
            )

    cov = np.outer(std_arr, std_arr) * corr
    return mean_arr, std_arr, corr, cov


def _compute_central_jacobian(
    func: Callable[[np.ndarray], float],
    mean_arr: np.ndarray,
    std_arr: np.ndarray,
) -> np.ndarray:
    """Compute central finite-difference Jacobian J_i = df/dx_i at the nominal point."""
    dim = int(mean_arr.size)
    jac = np.zeros(dim, dtype=np.float64)
    for idx in range(dim):
        scale = max(abs(float(mean_arr[idx])), float(std_arr[idx]))
        step = max(FD_REL_STEP * scale, FD_ABS_FLOOR)
        x_plus = mean_arr.copy()
        x_minus = mean_arr.copy()
        x_plus[idx] += step
        x_minus[idx] -= step
        y_plus = float(func(x_plus))
        y_minus = float(func(x_minus))
        if not (math.isfinite(y_plus) and math.isfinite(y_minus)):
            raise ValueError(f"Non-finite model evaluation during Jacobian FD step for index {idx}")
        jac[idx] = (y_plus - y_minus) / (2.0 * step)
    return jac


def _draw_correlated_samples(
    mean_arr: np.ndarray,
    std_arr: np.ndarray,
    corr: np.ndarray,
    n_samples: int,
    seed: int,
) -> Tuple[np.ndarray, str]:
    """Generate correlated Gaussian Monte Carlo samples via Cholesky (or PSD eigen fallback)."""
    rng = np.random.default_rng(seed)
    dim = int(mean_arr.size)
    z_mat = rng.standard_normal((n_samples, dim))
    eigvals = np.linalg.eigvalsh(corr)
    if float(np.min(eigvals)) > CHOLESKY_STRICT_PD_TOL:
        chol_l = np.linalg.cholesky(corr)
        correlated_unit = z_mat @ chol_l.T
        method = "cholesky"
    else:
        vals, vecs = np.linalg.eigh(corr)
        clipped = np.maximum(vals, 0.0)
        factor = vecs * np.sqrt(clipped)[None, :]
        correlated_unit = z_mat @ factor.T
        method = "psd_eigh"
    samples = mean_arr[None, :] + correlated_unit * std_arr[None, :]
    return samples, method


def _evaluate_mc_samples(
    func: Callable[[np.ndarray], float],
    samples: np.ndarray,
) -> np.ndarray:
    """Evaluate scalar model across all Monte Carlo sample rows with strict finiteness checks."""
    n_samples = int(samples.shape[0])
    y_first = float(func(samples[0]))
    if not math.isfinite(y_first):
        raise ValueError("Non-finite model output encountered on Monte Carlo sample 0")

    try:
        candidate = np.asarray(func(samples.T), dtype=np.float64)
    except Exception:
        candidate = None

    if candidate is not None and candidate.shape == (n_samples,):
        ref_scale = max(1.0, abs(y_first))
        if math.isfinite(float(candidate[0])) and abs(float(candidate[0]) - y_first) <= VEC_MATCH_REL_TOL * ref_scale:
            if not np.all(np.isfinite(candidate)):
                bad_count = int(np.sum(~np.isfinite(candidate)))
                raise ValueError(f"Monte Carlo evaluation produced {bad_count} non-finite sample(s)")
            return candidate

    out = np.empty(n_samples, dtype=np.float64)
    out[0] = y_first
    for row_idx in range(1, n_samples):
        val = float(func(samples[row_idx]))
        if not math.isfinite(val):
            raise ValueError(f"Non-finite model output encountered at Monte Carlo sample {row_idx}")
        out[row_idx] = val
    return out


def propagate_gum_vs_mc(
    func: Callable[[np.ndarray], float],
    means: Sequence[float],
    stds: Sequence[float],
    corr_matrix: Optional[Sequence[Sequence[float]]] = None,
    n_samples: int = DEFAULT_MC_SAMPLES,
    seed: int = DEFAULT_RANDOM_SEED,
    linearity_tol: float = DEFAULT_LINEARITY_TOL,
) -> Dict[str, Any]:
    """Propagate uncertainty by BOTH first-order GUM and correlated Cholesky Monte Carlo.

    Computes first-order GUM variance ``J @ Cov @ J.T`` using central finite
    differences and compares it against correlated Monte Carlo (JCGM 101).
    Sets ``linearity_warning = True`` whenever relative standard-deviation
    divergence OR normalized Jensen mean-shift exceeds ``linearity_tol``.
    """
    mean_arr, std_arr, corr, cov = _validate_uncertainty_inputs(
        means=means,
        stds=stds,
        corr_matrix=corr_matrix,
        n_samples=n_samples,
        linearity_tol=linearity_tol,
    )

    y_nominal = float(func(mean_arr))
    if not math.isfinite(y_nominal):
        raise ValueError(f"Non-finite nominal model output: {y_nominal}")

    jac = _compute_central_jacobian(func, mean_arr, std_arr)
    var_gum_raw = float(jac @ cov @ jac)
    diag_var = float(np.sum((jac * std_arr) ** 2))
    neg_tol = VAR_NEG_ROUND_TOL * max(1.0, diag_var)
    if var_gum_raw < -neg_tol:
        raise ValueError(f"Computed negative GUM variance ({var_gum_raw:.4e}); check covariance matrix")
    var_gum = max(0.0, var_gum_raw)
    std_gum = math.sqrt(var_gum)
    cov_cross_term = var_gum - diag_var

    samples, sampling_method = _draw_correlated_samples(mean_arr, std_arr, corr, n_samples, seed)
    y_mc = _evaluate_mc_samples(func, samples)

    mc_mean = float(np.mean(y_mc))
    mc_std = float(np.std(y_mc, ddof=1))
    mc_median = float(np.median(y_mc))
    q_low, q_high = np.quantile(y_mc, [CI95_LOW_QUANTILE, CI95_HIGH_QUANTILE])
    mc_ci95_low = float(q_low)
    mc_ci95_high = float(q_high)
    if mc_std > ZERO_STD_TOL:
        mc_skewness = float(np.mean(((y_mc - mc_mean) / mc_std) ** SKEW_POWER))
    else:
        mc_skewness = 0.0

    std_scale = max(mc_std, std_gum)
    if std_scale > ZERO_STD_TOL:
        rel_std_diff = abs(mc_std - std_gum) / std_scale
        mean_bias_over_std = abs(mc_mean - y_nominal) / std_scale
    else:
        rel_std_diff = 0.0
        mean_bias_over_std = 0.0

    mean_scale = max(abs(mc_mean), abs(y_nominal))
    rel_mean_diff = abs(mc_mean - y_nominal) / mean_scale if mean_scale > ZERO_STD_TOL else 0.0

    linearity_warning = bool(rel_std_diff > linearity_tol or mean_bias_over_std > linearity_tol)
    if linearity_warning:
        diagnostic = (
            f"LINEARITY_WARNING: First-order GUM diverges from correlated Monte Carlo "
            f"(rel_std_diff={rel_std_diff:.4f}, mean_bias/std={mean_bias_over_std:.4f}, tol={linearity_tol:.4f}). "
            f"Model nonlinearity / Jensen shift invalidates symmetric GUM approximation; report JCGM 101 MC CI."
        )
    else:
        diagnostic = (
            f"LINEARITY_OK: First-order GUM and correlated Monte Carlo agree within tolerance "
            f"(rel_std_diff={rel_std_diff:.4f}, mean_bias/std={mean_bias_over_std:.4f}, tol={linearity_tol:.4f})."
        )

    return {
        "status": "WARN_NONLINEAR" if linearity_warning else "PASS_LINEAR",
        "linearity_warning": linearity_warning,
        "linearity_tol": float(linearity_tol),
        "n_samples": int(n_samples),
        "seed": int(seed),
        "sampling_method": sampling_method,
        "gum": {
            "nominal": y_nominal,
            "variance": var_gum,
            "std": std_gum,
            "ci95_symmetric": [y_nominal - Z_SCORE_95 * std_gum, y_nominal + Z_SCORE_95 * std_gum],
            "jacobian": [float(v) for v in jac],
            "uncorrelated_variance": diag_var,
            "covariance_cross_term": cov_cross_term,
        },
        "monte_carlo": {
            "mean": mc_mean,
            "median": mc_median,
            "std": mc_std,
            "ci95_quantile": [mc_ci95_low, mc_ci95_high],
            "skewness": mc_skewness,
        },
        "comparison": {
            "rel_std_diff": rel_std_diff,
            "rel_mean_diff": rel_mean_diff,
            "mean_bias": mc_mean - y_nominal,
            "mean_bias_over_std": mean_bias_over_std,
        },
        "diagnostic_message": diagnostic,
    }


# ---------------------------------------------------------------------------
# Safe AST mathematical expression evaluator for CLI (zero eval/exec)
# ---------------------------------------------------------------------------
_SAFE_MATH_FUNCS: Dict[str, Callable[[Any], Any]] = {
    "exp": np.exp,
    "log": np.log,
    "log10": np.log10,
    "sqrt": np.sqrt,
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "abs": np.abs,
}

_BUILTIN_EXPR_CONSTANTS: Dict[str, float] = {
    "R": R_GAS_J_PER_MOL_K,
    "k_B": K_BOLTZMANN_J_PER_K,
    "kB": K_BOLTZMANN_J_PER_K,
    "N_A": N_AVOGADRO_PER_MOL,
    "NA": N_AVOGADRO_PER_MOL,
    "eV": EV_TO_JOULE,
    "h": H_PLANCK_J_S,
    "c": C_LIGHT_M_PER_S,
    "pi": float(math.pi),
}


def _eval_ast_math_node(node: ast.AST, env: Mapping[str, Any]) -> Any:
    """Recursively evaluate a whitelisted mathematical AST expression without eval/exec."""
    if isinstance(node, ast.Expression):
        return _eval_ast_math_node(node.body, env)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise ValueError(f"Unknown symbol {node.id!r} in expression")
    if isinstance(node, ast.UnaryOp):
        operand = _eval_ast_math_node(node.operand, env)
        if isinstance(node.op, ast.UAdd):
            return +operand
        if isinstance(node.op, ast.USub):
            return -operand
        raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
    if isinstance(node, ast.BinOp):
        left = _eval_ast_math_node(node.left, env)
        right = _eval_ast_math_node(node.right, env)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.Pow):
            return left ** right
        raise ValueError(f"Unsupported binary operator: {type(node.op).__name__}")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn_name = node.func.id
        if fn_name not in _SAFE_MATH_FUNCS:
            raise ValueError(f"Unsupported math function {fn_name!r}; allowed: {sorted(_SAFE_MATH_FUNCS)}")
        if len(node.args) != 1 or node.keywords:
            raise ValueError(f"Function {fn_name!r} requires exactly one positional argument")
        arg_val = _eval_ast_math_node(node.args[0], env)
        return _SAFE_MATH_FUNCS[fn_name](arg_val)
    raise ValueError(f"Disallowed AST construct in math expression: {type(node).__name__}")


def build_safe_expression_func(
    expr: str,
    var_names: Sequence[str],
) -> Callable[[np.ndarray], Any]:
    """Compile a math expression string into a safe AST-evaluated callable over vector ``x``."""
    parsed = ast.parse(expr.strip(), mode="eval")
    ordered_names = list(var_names)

    def _model(x_vec: np.ndarray) -> Any:
        env: Dict[str, Any] = dict(_BUILTIN_EXPR_CONSTANTS)
        for idx, name in enumerate(ordered_names):
            env[name] = x_vec[idx]
        return _eval_ast_math_node(parsed, env)

    return _model


def _parse_var_specs(var_specs: Sequence[str]) -> Tuple[List[str], List[float], List[float]]:
    """Parse CLI variable specifications of the form ``name=mean,std``."""
    names: List[str] = []
    means: List[float] = []
    stds: List[float] = []
    seen = set()
    for spec in var_specs:
        if "=" not in spec:
            raise ValueError(f"Invalid --vars entry {spec!r}; expected 'name=mean,std'")
        name_part, val_part = spec.split("=", 1)
        name = name_part.strip()
        if not name or not name.isidentifier():
            raise ValueError(f"Invalid variable identifier {name!r}")
        if name in seen:
            raise ValueError(f"Duplicate variable name {name!r}")
        parts = [p.strip() for p in val_part.split(",")]
        if len(parts) != 2:
            raise ValueError(f"Invalid --vars values in {spec!r}; expected 'mean,std'")
        seen.add(name)
        names.append(name)
        means.append(float(parts[0]))
        stds.append(float(parts[1]))
    return names, means, stds


def _parse_corr_specs(var_names: Sequence[str], corr_specs: Sequence[str]) -> np.ndarray:
    """Parse CLI correlation entries of the form ``var_a,var_b=r`` into a correlation matrix."""
    dim = len(var_names)
    idx_map = {name: idx for idx, name in enumerate(var_names)}
    corr = np.eye(dim, dtype=np.float64)
    for spec in corr_specs:
        if "=" not in spec:
            raise ValueError(f"Invalid --corr entry {spec!r}; expected 'var_a,var_b=r'")
        pair_part, r_part = spec.split("=", 1)
        pair = [p.strip() for p in pair_part.split(",")]
        if len(pair) != 2:
            raise ValueError(f"Invalid --corr pair {spec!r}; expected 'var_a,var_b=r'")
        va, vb = pair[0], pair[1]
        if va not in idx_map or vb not in idx_map:
            raise ValueError(f"Unknown variable in --corr entry {spec!r}")
        if va == vb:
            raise ValueError(f"Self-correlation in --corr entry {spec!r} is redundant")
        r_val = float(r_part.strip())
        ia, ib = idx_map[va], idx_map[vb]
        corr[ia, ib] = r_val
        corr[ib, ia] = r_val
    return corr


# ---------------------------------------------------------------------------
# Command-line interface: ``plausibility`` and ``uncertainty``
# ---------------------------------------------------------------------------
def _build_cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CODATA physical plausibility bands and GUM-vs-Monte-Carlo uncertainty guard."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_plaus = subparsers.add_parser(
        "plausibility",
        help="Check a physical quantity against CODATA-anchored order-of-magnitude bands.",
    )
    p_plaus.add_argument("--quantity", required=True, help="Quantity name (e.g. bond_length, reynolds, work_function)")
    p_plaus.add_argument("--value", required=True, type=float, help="Numeric value (SI by default, or use --unit)")
    p_plaus.add_argument("--unit", default="SI", help="Optional unit to convert to SI (e.g. angstrom, eV, kJ/mol, g/cm3)")
    p_plaus.add_argument("--domain", default="chemistry", help="Physical domain (chemistry, materials, biology, physics, microfluidics)")
    p_plaus.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as FAIL")

    p_unc = subparsers.add_parser(
        "uncertainty",
        help="Propagate correlated uncertainty via GUM (JCGM 100) and Monte Carlo (JCGM 101).",
    )
    p_unc.add_argument("--expr", required=True, help="Math expression (e.g. 'A * exp(-Ea / (R * T))')")
    p_unc.add_argument("--vars", nargs="+", required=True, help="Variables as name=mean,std (e.g. Ea=80000,3000 T=300,5)")
    p_unc.add_argument("--corr", nargs="*", default=[], help="Pairwise correlations as a,b=r")
    p_unc.add_argument("--samples", type=int, default=DEFAULT_MC_SAMPLES, help="Monte Carlo sample count")
    p_unc.add_argument("--seed", type=int, default=DEFAULT_RANDOM_SEED, help="Random seed for Monte Carlo")
    p_unc.add_argument("--linearity-tol", type=float, default=DEFAULT_LINEARITY_TOL, help="Relative GUM-vs-MC tolerance")
    p_unc.add_argument("--fail-on-nonlinear", action="store_true", help="Exit non-zero when linearity_warning is True")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entry point for ``plausibility`` and ``uncertainty`` subcommands."""
    parser = _build_cli_parser()
    args = parser.parse_args(argv)

    if args.command == "plausibility":
        val_si = convert_to_si(args.value, args.unit)
        result = check_physical_plausibility(args.quantity, val_si, domain=args.domain)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if result["status"] == "FAIL":
            return CLI_EXIT_FAIL
        if args.strict and result["status"] == "WARN":
            return CLI_EXIT_FAIL
        return 0

    if args.command == "uncertainty":
        names, means, stds = _parse_var_specs(args.vars)
        corr = _parse_corr_specs(names, args.corr) if args.corr else None
        model_fn = build_safe_expression_func(args.expr, names)
        result = propagate_gum_vs_mc(
            func=model_fn,
            means=means,
            stds=stds,
            corr_matrix=corr,
            n_samples=args.samples,
            seed=args.seed,
            linearity_tol=args.linearity_tol,
        )
        result["expression"] = args.expr
        result["variables"] = names
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if args.fail_on_nonlinear and result["linearity_warning"]:
            return CLI_EXIT_FAIL
        return 0

    return CLI_EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
