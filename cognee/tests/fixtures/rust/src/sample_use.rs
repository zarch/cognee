// Rust use statement patterns - demonstrating various import forms

// Regular imports
#[allow(unused_imports)]
use serde::{Deserialize, Serialize};
#[allow(unused_imports)]
use std::fmt::{self, Display};

// Aliased imports
#[allow(unused_imports)]
use std::collections::HashSet as Set;
#[allow(unused_imports)]
use std::path::Path as FilePath;

// Wildcard imports
#[allow(unused_imports)]
use std::io::*;

// Re-exports
pub use std::fmt::Debug;

// Local imports
#[allow(unused_imports)]
use crate::sample_basic::Calculator;
