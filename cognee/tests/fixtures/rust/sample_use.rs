// Rust use statement patterns - demonstrating various import forms

// Regular imports
#[allow(unused_imports)]
use std::fmt::{self, Display};
#[allow(unused_imports)]
use serde::{Deserialize, Serialize};

// Aliased imports
#[allow(unused_imports)]
use std::path::Path as FilePath;
#[allow(unused_imports)]
use std::collections::HashSet as Set;

// Wildcard imports
#[allow(unused_imports)]
use std::io::*;

// Re-exports
pub use std::fmt::Debug;

// Local imports
#[allow(unused_imports)]
use crate::sample_basic::Calculator;