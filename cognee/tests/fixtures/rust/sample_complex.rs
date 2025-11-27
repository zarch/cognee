// Complex Rust example combining multiple features
use std::collections::HashMap;
use std::fs::File;
use std::io::{self, Read, Write};
use serde::{Deserialize, Serialize};
use std::sync::{Arc, Mutex};

use crate::sample_types::{Cache};
use crate::sample_basic::Calculator;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Config {
    pub database_url: String,
    pub port: u16,
    pub max_connections: u32,
    pub timeout_seconds: u64,
}

impl Config {
    pub fn new(database_url: String, port: u16) -> Self {
        Self { 
            database_url, 
            port,
            max_connections: 10,
            timeout_seconds: 30,
        }
    }
    
    pub fn load_from_file(path: &str) -> io::Result<Self> {
        let mut file = File::open(path)?;
        let mut contents = String::new();
        file.read_to_string(&mut contents)?;
        Ok(serde_json::from_str(&contents)?)
    }
    
    pub fn save_to_file(&self, path: &str) -> io::Result<()> {
        let contents = serde_json::to_string_pretty(self)?;
        let mut file = File::create(path)?;
        file.write_all(contents.as_bytes())
    }
}

pub trait Database {
    fn connect(&self) -> Result<(), DatabaseError>;
    fn save_config(&self, config: &Config) -> Result<(), DatabaseError>;
    fn get_config(&self, id: u32) -> Result<Option<Config>, DatabaseError>;
}

#[derive(Debug)]
pub enum DatabaseError {
    ConnectionError(String),
    QueryError(String),
    SerializationError(serde_json::Error),
}

impl std::fmt::Display for DatabaseError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            DatabaseError::ConnectionError(msg) => write!(f, "Connection error: {}", msg),
            DatabaseError::QueryError(msg) => write!(f, "Query error: {}", msg),
            DatabaseError::SerializationError(err) => write!(f, "Serialization error: {}", err),
        }
    }
}

impl std::error::Error for DatabaseError {}

impl From<serde_json::Error> for DatabaseError {
    fn from(err: serde_json::Error) -> Self {
        Self::SerializationError(err)
    }
}

pub struct PostgreSQLDatabase {
    connection_string: String,
    #[allow(dead_code)]
    calculator: Calculator,
}

impl PostgreSQLDatabase {
    pub fn new(connection_string: String) -> Self {
        Self {
            connection_string,
            calculator: Calculator::new(),
        }
    }
}

impl Database for PostgreSQLDatabase {
    fn connect(&self) -> Result<(), DatabaseError> {
        println!("Connecting to {}", self.connection_string);
        // In a real implementation, this would establish an actual connection
        Ok(())
    }
    
    fn save_config(&self, config: &Config) -> Result<(), DatabaseError> {
        println!("Saving config to PostgreSQL: {:?}", config);
        Ok(())
    }
    
    fn get_config(&self, id: u32) -> Result<Option<Config>, DatabaseError> {
        println!("Getting config {} from PostgreSQL", id);
        Ok(None)
    }
}

// Generic service with multiple trait bounds
pub struct ConfigService<D: Database, C: Cache> {
    database: Arc<Mutex<D>>,
    cache: Arc<Mutex<C>>,
}

impl<D: Database, C: Cache> ConfigService<D, C> {
    pub fn new(database: D, cache: C) -> Self {
        Self {
            database: Arc::new(Mutex::new(database)),
            cache: Arc::new(Mutex::new(cache)),
        }
    }
    
    pub fn save_and_cache(&self, config: &Config, id: u32) -> Result<(), DatabaseError> {
        let db = self.database.lock().unwrap();
        db.save_config(config)?;
        
        let cache_key = format!("config:{}", id);
        let config_json = serde_json::to_string(config)?;
        
        drop(db);
        let mut cache = self.cache.lock().unwrap();
        cache.set(&cache_key, config_json);
        
        Ok(())
    }
}

pub fn create_user_service() -> ConfigService<PostgreSQLDatabase, HashMap<String, String>> {
    let db = PostgreSQLDatabase::new("postgresql://localhost:5432/mydb".to_string());
    let cache = HashMap::new();
    ConfigService::new(db, cache)
}

pub fn demo_main() {
    let config = Config::new("sqlite://app.db".to_string(), 5432);
    let service = create_user_service();
    
    if let Err(e) = service.save_and_cache(&config, 1) {
        eprintln!("Error saving config: {}", e);
    }
}