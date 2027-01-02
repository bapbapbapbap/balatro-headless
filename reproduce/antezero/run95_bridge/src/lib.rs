//! `run95_bridge`: AnteZero's `sim::balatro` environment (`BalEnv`, RLBalatro's 152-action layer) with a `Game` put in it from a state dump.
//!
//! **AnteZero is not ours.** namecallfilter/antezero (https://github.com/namecallfilter/antezero, MIT), branch run95-gcp, pinned at
//! 31184da5315839aef26db86d3e49b90393e4899d; Run95's checkpoint sha256 06e896f762abe94dcbf8bad85b7185d5c6fdf93925c8b97548a7b44f7dd269a8.
//! This crate calls its `sim` crate (from that clone, unchanged): `Game::from_dump`, `Game::to_dump`, `Game::resample_hidden`,
//! `Game::new_run` (through `BalEnv::reset`), `BalEnv::new`, `BalEnv::write_all_obs`, `BalEnv::step_select` and the public fields of `BalEnv`.
//! Its own Python class over `BalEnv` (`BalatroCoreEnv`) has no way to put a given `Game` in it; that is all this adds.
//!
//! **Ours** (Claude's, reviewed by chud): this file. docs/hypotheses-reweight.md, design 2.
//!
//! `record` is always on, so each `step` returns the game actions it played, as `BalEnv` writes them (`sim/src/balatro/mod.rs` 818, 916,
//! 961, 976, 1102): the action's own lines, then the ones `auto_advance` played.

use numpy::{PyReadwriteArray1, PyReadwriteArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sim::balatro::hand_eval::HS_CTX;
use sim::balatro::obs::{OBS_SIZE, SEL_F};
use sim::balatro::{BalConfig, BalEnv, BalStepInfo, N_ACTIONS, N_SEL_VERBS};
use sim::data::Back;
use sim::game::Game;
use sim::{Stake, json};

fn back_of(key: &str) -> PyResult<Back> {
	match Back::from_key(key) {
		Some(b) if b.is_simulated() => Ok(b),
		_ => Err(PyValueError::new_err(format!("deck {key:?}: not one AnteZero's sim plays"))),
	}
}

fn stake_of(s: u8) -> PyResult<Stake> {
	Stake::try_from(s).map_err(|e| PyValueError::new_err(e.to_string()))
}

fn info_dict<'py>(py: Python<'py>, s: &BalStepInfo) -> PyResult<Bound<'py, PyDict>> {
	let d = PyDict::new(py);
	d.set_item("reward", s.reward)?;
	d.set_item("terminated", s.terminated != 0)?;
	d.set_item("truncated", s.truncated != 0)?;
	d.set_item("won", s.won != 0)?;
	d.set_item("illegal", s.illegal != 0)?;
	d.set_item("ante", s.ante)?;
	d.set_item("round", s.round)?;
	d.set_item("blinds", s.blinds)?;
	d.set_item("dead_end", s.dead_end != 0)?;
	d.set_item("softlocks_avoided", s.softlocks_avoided)?;
	Ok(d)
}

/// One run's `BalEnv`. Its fields outside the `Game` (the last play's share of the blind, whether the jokers were ordered in this phase,
/// skips waiting to be paid, ...) carry from decision to decision; `load` replaces only the `Game`.
#[pyclass(module = "run95_bridge", unsendable)]
struct Env {
	env: BalEnv,
	/// Saved games and the fields beside them (`save` / `restore`), to try a move and take it back.
	saved: Vec<(Game, Side)>,
}

#[derive(Clone, Copy)]
struct Side {
	steps: i32,
	endless: bool,
	win_score: f64,
	last_play_blind: f64,
	joker_ordered_in_phase: bool,
	blind_factor: f32,
	skips_pending: i32,
	blue_seals: i32,
	earned: f64,
	earned_scaled: f64,
	softlocks: i32,
}

impl Side {
	fn of(e: &BalEnv) -> Side {
		Side {
			steps: e.steps,
			endless: e.endless,
			win_score: e.win_score,
			last_play_blind: e.last_play_blind,
			joker_ordered_in_phase: e.joker_ordered_in_phase,
			blind_factor: e.blind_factor,
			skips_pending: e.skips_pending,
			blue_seals: e.blue_seals,
			earned: e.earned,
			earned_scaled: e.earned_scaled,
			softlocks: e.softlocks,
		}
	}

	fn put(self, e: &mut BalEnv) {
		e.steps = self.steps;
		e.endless = self.endless;
		e.win_score = self.win_score;
		e.last_play_blind = self.last_play_blind;
		e.joker_ordered_in_phase = self.joker_ordered_in_phase;
		e.blind_factor = self.blind_factor;
		e.skips_pending = self.skips_pending;
		e.blue_seals = self.blue_seals;
		e.earned = self.earned;
		e.earned_scaled = self.earned_scaled;
		e.softlocks = self.softlocks;
	}
}

#[pymethods]
impl Env {
	#[new]
	#[pyo3(signature = (endless_ante = 16, disable_softlocks = false, hide_face_down = true, max_steps = 1_000_000_000))]
	fn new(endless_ante: i32, disable_softlocks: bool, hide_face_down: bool, max_steps: i32) -> Env {
		let cfg = BalConfig {
			endless_ante,
			disable_softlocks,
			hide_face_down,
			max_steps,
			record: true,
			..BalConfig::default()
		};
		Env { env: BalEnv::new(cfg), saved: Vec::new() }
	}

	/// Saves the game and the fields beside it; `restore` puts the last one saved back.
	fn save(&mut self) {
		self.saved.push((self.env.g.clone(), Side::of(&self.env)));
	}

	fn restore(&mut self) -> PyResult<()> {
		let (g, side) = self.saved.pop().ok_or_else(|| PyValueError::new_err("restore: nothing saved"))?;
		self.env.g = g;
		side.put(&mut self.env);
		self.env.script.clear();
		Ok(())
	}

	/// A new run's dump for this deck and stake (`Game::new_run`, AnteZero's own), the template every field the view doesn't show comes from.
	#[staticmethod]
	fn new_run_dump(seed: &str, back: &str, stake: u8) -> PyResult<String> {
		Ok(Game::new_run(seed, back_of(back)?, stake_of(stake)?).to_dump().to_string())
	}

	/// A new run of AnteZero's own sim from a seed (its `BalEnv::reset`, forced moves played); returns the start's script lines.
	fn reset(&mut self, seed: &str, back: &str, stake: u8) -> PyResult<Vec<String>> {
		self.env.cfg.back = back_of(back)?;
		self.env.cfg.stake = stake_of(stake)?;
		self.env.start = None;
		self.env.reset(seed);
		Ok(self.take_script())
	}

	/// Puts the game a state dump describes in the environment (`Game::from_dump`), then, with `resample`, refills what a player can't
	/// know (`Game::resample_hidden(resample)`). ValueError if AnteZero's sim can't take the dump.
	#[pyo3(signature = (dump, resample = None))]
	fn load(&mut self, py: Python<'_>, dump: &str, resample: Option<&str>) -> PyResult<()> {
		let mut g = py
			.detach(|| {
				let j = json::parse(dump).map_err(|e| format!("state dump: {e}"))?;
				Game::from_dump(&j).map_err(|e| e.to_string())
			})
			.map_err(PyValueError::new_err)?;
		g.set_tracing(false);
		g.setup.endless = self.env.cfg.endless_ante > 8;
		if let Some(seed) = resample {
			g.resample_hidden(seed);
		}
		self.env.g = g;
		self.env.script.clear();
		Ok(())
	}

	/// The game as AnteZero's dump (`Game::to_dump`, JSON).
	fn dump(&mut self) -> String {
		self.env.g.to_dump().to_string()
	}

	/// Writes the observation, selection features, action mask, selection specs and hand context (`BalEnv::write_all_obs`).
	fn observe(
		&mut self, mut obs: PyReadwriteArray1<'_, f32>, mut sel: PyReadwriteArray1<'_, f32>, mut mask: PyReadwriteArray1<'_, u8>,
		mut specs: PyReadwriteArray2<'_, i32>, mut hctx: PyReadwriteArray1<'_, i32>,
	) -> PyResult<()> {
		self.env.write_all_obs(obs.as_slice_mut()?, sel.as_slice_mut()?, mask.as_slice_mut()?, specs.as_slice_mut()?, hctx.as_slice_mut()?);
		Ok(())
	}

	/// One environment step (`BalEnv::step_select`): the step's info and the game actions it played, as script lines.
	#[expect(clippy::needless_pass_by_value, reason = "PyO3 extracts the picks list by value")]
	fn step<'py>(&mut self, py: Python<'py>, action: i32, picks: Vec<i32>) -> PyResult<(Bound<'py, PyDict>, Vec<String>)> {
		self.env.script.clear();
		let info = self.env.step_select(action, &picks);
		Ok((info_dict(py, &info)?, self.take_script()))
	}

	/// The environment's fields outside the `Game`, to put back with `set_side` (a decision tried on two resamples starts from the same ones).
	fn side<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
		let e = &self.env;
		let d = PyDict::new(py);
		d.set_item("steps", e.steps)?;
		d.set_item("endless", e.endless)?;
		d.set_item("win_score", e.win_score)?;
		d.set_item("last_play_blind", e.last_play_blind)?;
		d.set_item("joker_ordered_in_phase", e.joker_ordered_in_phase)?;
		d.set_item("blind_factor", e.blind_factor)?;
		d.set_item("skips_pending", e.skips_pending)?;
		d.set_item("blue_seals", e.blue_seals)?;
		d.set_item("earned", e.earned)?;
		d.set_item("earned_scaled", e.earned_scaled)?;
		d.set_item("softlocks", e.softlocks)?;
		Ok(d)
	}

	fn set_side(&mut self, d: &Bound<'_, PyDict>) -> PyResult<()> {
		let get = |k: &str| -> PyResult<Bound<'_, PyAny>> {
			d.get_item(k)?.ok_or_else(|| PyValueError::new_err(format!("side: no {k}")))
		};
		let e = &mut self.env;
		e.steps = get("steps")?.extract()?;
		e.endless = get("endless")?.extract()?;
		e.win_score = get("win_score")?.extract()?;
		e.last_play_blind = get("last_play_blind")?.extract()?;
		e.joker_ordered_in_phase = get("joker_ordered_in_phase")?.extract()?;
		e.blind_factor = get("blind_factor")?.extract()?;
		e.skips_pending = get("skips_pending")?.extract()?;
		e.blue_seals = get("blue_seals")?.extract()?;
		e.earned = get("earned")?.extract()?;
		e.earned_scaled = get("earned_scaled")?.extract()?;
		e.softlocks = get("softlocks")?.extract()?;
		Ok(())
	}

	#[getter]
	fn state(&self) -> String {
		self.env.g.flow.state.name().to_string()
	}

	#[getter]
	fn back(&self) -> String {
		self.env.g.setup.back.key().to_string()
	}

	#[getter]
	fn stake(&self) -> u8 {
		u8::from(self.env.g.setup.stake)
	}

	#[getter]
	fn ante(&self) -> i32 {
		self.env.g.run.ante
	}

	#[getter]
	fn won(&self) -> bool {
		self.env.g.run_won()
	}

	#[getter]
	fn over(&self) -> bool {
		self.env.g.is_terminal()
	}

	#[getter]
	fn blinds_cleared(&self) -> u32 {
		self.env.g.run.blinds_cleared
	}
}

impl Env {
	fn take_script(&mut self) -> Vec<String> {
		let lines = self.env.script.lines().map(str::to_string).collect();
		self.env.script.clear();
		lines
	}
}

/// (OBS_SIZE, SEL_F, N_ACTIONS, N_SEL_VERBS, HS_CTX): the array sizes `observe` writes.
#[pyfunction]
fn sizes() -> (usize, usize, usize, usize, usize) {
	(OBS_SIZE, SEL_F, N_ACTIONS, N_SEL_VERBS, HS_CTX)
}

#[pymodule]
fn run95_bridge(m: &Bound<'_, PyModule>) -> PyResult<()> {
	m.add_class::<Env>()?;
	m.add_function(wrap_pyfunction!(sizes, m)?)?;
	m.add("ANTEZERO_COMMIT", "31184da5315839aef26db86d3e49b90393e4899d")?;
	Ok(())
}
