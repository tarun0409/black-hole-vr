import math

import numpy as np
import pytest

from tools.lens01_reference import Path, critical_cosine, momentum, trace


@pytest.mark.parametrize("r", [60., 3., 2.0001, 2., 1.9999, .75])
def test_falling_tetrad_and_boundary(r):
    a = math.acos(critical_cosine(r, True))
    c, s = math.cos(a), math.sin(a)
    e, l, dr, null, omega = momentum(r, c, s, True)
    assert abs(null) < 5e-15
    assert omega == pytest.approx(1., abs=2e-15)
    assert l/e == pytest.approx(math.sqrt(27), abs=3e-13)
    assert dr == pytest.approx(math.sqrt(2/r)+c, abs=5e-15)
    for offset, kind in ((-1e-5, "escape"), (1e-5, "capture")):
        assert trace(r, math.cos(a+offset), math.sin(a+offset), True).kind == kind


def test_static_branch_radial_and_circular_limits():
    assert critical_cosine(2.5,False)>0
    with pytest.raises(ValueError):
        critical_cosine(2.,False)
    assert trace(3,0,1,False).kind=="critical"
    assert trace(.75,-1,0,True).kind=="excluded"
    assert trace(.75,1,0,True).kind=="escape"


def test_quadrature_weak_field_deflection():
    b=1000.
    root=min(x.real for x in np.roots([2,-1,0,1/b**2]) if x.real>0)
    path=Path("escape",[(0.,root),(root,0.)],1/b**2,root)
    deflection=path.angle()-math.pi
    assert abs(deflection-(4/b+15*math.pi/(4*b*b)))<5e-8


def test_photon_sphere_tangent_limit():
    # An independently integrated order-12 Taylor solution at two step sizes
    # gives this angle (agreement <3e-8 rad). Resolves the quadrature peak at u=1/3.
    a=math.pi/2-1e-9
    assert trace(3.,math.cos(a),math.sin(a),False).angle()==pytest.approx(22.4405205,abs=5e-7)
