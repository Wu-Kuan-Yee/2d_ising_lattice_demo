"""2D Ising model Monte Carlo toolkit.

Pure computation, no web dependencies.  Sub-modules:

- ``kernels``      numba-compiled Metropolis / Wolff updates and energy
- ``exact``        exact results: Onsager (infinite lattice), Kaufman (finite torus),
                   critical two-point function
- ``sampler``      stateful ``IsingSampler`` wrapping the kernels
- ``batch``        independent Markov chains in parallel processes
- ``correlation``  two-point function G(r) from raw samples, blocking / jackknife errors, fits,
                   the energy field and three-point products
- ``measure``      two- and three-point functions at chosen positions (complex coordinates),
                   configuration plots
- ``coarse``       block-spin (majority-rule) coarse graining and crops
- ``conformal``    conformal maps of the square and nearest-neighbour rendering
- ``figures``      matplotlib figures of conformal pictures
- ``io``           .npz + .json configuration files with full provenance
"""
from .exact import TC

__version__ = "1.1.0"
__all__ = ["TC", "__version__"]
