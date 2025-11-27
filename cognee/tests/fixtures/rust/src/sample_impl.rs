// Rust implementation blocks and methods
use crate::sample_types::User;
use std::fmt::{self, Display};

impl User {
    pub fn new(name: String, age: u32) -> Self {
        Self {
            name,
            age,
            active: true,
        }
    }

    pub fn deactivate(&mut self) {
        self.active = false;
    }

    pub fn is_adult(&self) -> bool {
        self.age >= 18
    }

    pub fn birthday(&mut self) {
        self.age += 1;
    }
}

impl Display for User {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "User {} ({}), active: {}",
            self.name, self.age, self.active
        )
    }
}

// Example of implementation with generics
impl<T> From<T> for User
where
    T: Into<String>,
{
    fn from(name: T) -> Self {
        Self {
            name: name.into(),
            age: 0,
            active: true,
        }
    }
}
