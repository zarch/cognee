// Rust structs, enums, and traits
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct User {
    pub name: String,
    pub age: u32,
    pub active: bool,
}

#[derive(Debug)]
pub enum Status {
    Active,
    Inactive,
    Pending { message: String },
    Failed(CustomError),
}

#[derive(Debug)]
pub struct CustomError {
    pub message: String,
}

impl std::fmt::Display for CustomError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{}", self.message)
    }
}

impl std::error::Error for CustomError {}

pub trait Repository {
    fn find_by_id(&self, id: u32) -> Option<User>;
    fn save(&mut self, user: &User) -> Result<(), std::io::Error>;
    fn delete(&mut self, id: u32) -> Result<bool, std::io::Error>;
}

pub trait Cache {
    fn get(&self, key: &str) -> Option<String>;
    fn set(&mut self, key: &str, value: String);
}

// Implement Cache for HashMap
impl Cache for HashMap<String, String> {
    fn get(&self, key: &str) -> Option<String> {
        self.get(key).cloned()
    }

    fn set(&mut self, key: &str, value: String) {
        self.insert(key.to_string(), value);
    }
}

// Generic struct
#[allow(dead_code)]
pub struct Database<T: Repository> {
    repository: T,
    cache: Option<Box<dyn Cache>>,
}

impl<T: Repository> Database<T> {
    pub fn new(repository: T) -> Self {
        Self {
            repository,
            cache: None,
        }
    }

    pub fn with_cache(mut self, cache: Box<dyn Cache>) -> Self {
        self.cache = Some(cache);
        self
    }
}

// Custom wrapper type for Vec to demonstrate trait implementation
#[derive(Default)]
pub struct UserList {
    pub users: Vec<User>,
}

impl Repository for UserList {
    fn find_by_id(&self, id: u32) -> Option<User> {
        self.users.get(id as usize).cloned()
    }

    fn save(&mut self, user: &User) -> Result<(), std::io::Error> {
        if self.users.len() <= user.age as usize {
            self.users
                .resize(user.age as usize + 1, User::new("Default".to_string(), 0));
        }
        self.users[user.age as usize] = user.clone();
        Ok(())
    }

    fn delete(&mut self, id: u32) -> Result<bool, std::io::Error> {
        if self.users.len() > id as usize {
            self.users.remove(id as usize);
            Ok(true)
        } else {
            Ok(false)
        }
    }
}
