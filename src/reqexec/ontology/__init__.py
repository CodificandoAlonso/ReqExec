"""Dominio universal: núcleo ontológico, perfiles de dominio y exportación OWL.

Requisitos: RF-16
"""

from reqexec.ontology.universal import (
    ProfileError,
    UniversalDomain,
    domain_from_profile,
    list_profiles,
    load_core,
    load_profile,
)

__all__ = [
    "ProfileError",
    "UniversalDomain",
    "domain_from_profile",
    "list_profiles",
    "load_core",
    "load_profile",
]
