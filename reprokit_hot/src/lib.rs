use pyo3::prelude::*;
use rand::prelude::*;
use rand_chacha::ChaCha8Rng;

/// Vectorized bootstrap sample means (Rust hot path).
#[pyfunction]
fn bootstrap_means_rs(values: Vec<f64>, n_boot: usize, seed: u64) -> PyResult<Vec<f64>> {
    let n = values.len();
    if n == 0 {
        return Ok(vec![]);
    }
    let mut rng = ChaCha8Rng::seed_from_u64(seed);
    let mut out = Vec::with_capacity(n_boot);
    for _ in 0..n_boot {
        let mut sum = 0.0f64;
        for _ in 0..n {
            let idx = rng.gen_range(0..n);
            sum += values[idx];
        }
        out.push(sum / n as f64);
    }
    Ok(out)
}

#[pymodule]
fn reprokit_hot(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(bootstrap_means_rs, m)?)?;
    Ok(())
}