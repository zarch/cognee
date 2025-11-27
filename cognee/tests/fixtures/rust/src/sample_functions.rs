// Define basic types for the examples
pub struct User {
    name: String,
    age: u32,
}

pub trait JsonSerializable {
    fn to_json(&self) -> Result<String, serde_json::Error>;
}

pub trait Display {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result;
}

pub enum DatabaseError {
    ConnectionError,
    QueryError,
}

pub struct ConfigService<D, C> {
    database: D,
    cache: C,
}

// Enhanced function signatures for Phase 1 testing

// Basic function with different visibility and qualifiers
pub fn public_function(x: i32, y: String) -> Result<Vec<String>, std::io::Error> {
    Ok(vec![x.to_string(), y])
}

fn private_function<T: std::fmt::Display>(arg: T) -> impl std::fmt::Display {
    format!("Display: {}", arg)
}

pub(crate) fn crate_function() -> Option<String> {
    Some("crate function".to_string())
}

// Async functions
pub async fn async_function(url: &str) -> Result<String, reqwest::Error> {
    let response = reqwest::get(url).await?;
    response.text().await
}

async fn private_async_function<T: serde::Serialize>(data: T) -> Result<(), serde_json::Error> {
    let json = serde_json::to_string(&data)?;
    println!("{}", json);
    Ok(())
}

// Generic functions with lifetimes
pub fn generic_function<T, U>(first: T, second: U) -> (T, U) {
    (first, second)
}

pub fn lifetime_function<'a>(s: &'a str) -> &'a str {
    s.trim()
}

pub fn complex_generic<'a, T: std::fmt::Display + Clone>(
    items: &'a [T],
) -> impl Iterator<Item = &'a T> {
    items.iter()
}

// Functions with where clauses
fn where_clause_function<T, U>(a: T, b: U) -> bool
where
    T: PartialEq<U> + std::fmt::Debug,
    U: Clone + std::fmt::Display,
{
    println!("Comparing: {:?} with {}", a, b);
    a == b.clone()
}

// Unsafe functions
pub unsafe fn unsafe_function(ptr: *const i32) -> i32 {
    *ptr
}

unsafe fn private_unsafe_function() {
    println!("Dangerous operation");
}

// Function with attributes
#[allow(dead_code)]
fn attributed_function(param: u64) -> String {
    param.to_string()
}

#[cfg(test)]
mod test_module {
    #[test]
    fn test_function() {
        assert_eq!(1, 1);
    }
}

// Methods with enhanced signatures
impl User {
    pub fn new(name: String, age: u32) -> Self {
        User { name, age }
    }

    pub fn get_name(&self) -> &str {
        &self.name
    }

    pub fn set_age(&mut self, age: u32) {
        self.age = age;
    }

    async fn save_to_database(&self) -> Result<(), DatabaseError> {
        // Implementation would go here
        Ok(())
    }

    fn validate<T: std::fmt::Display>(&self, validator: T) -> bool
    where
        T: Fn(&str) -> bool,
    {
        validator(&self.name)
    }
}

// Trait implementations with enhanced methods
impl std::fmt::Display for User {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "User: {} (age: {})", self.name, self.age)
    }
}

impl<T: serde::Serialize> JsonSerializable for T {
    fn to_json(&self) -> Result<String, serde_json::Error> {
        serde_json::to_string(self)
    }
}

// Function pointers and closures
pub fn higher_order_function<F>(func: F) -> i32
where
    F: Fn(i32, i32) -> i32,
{
    func(5, 3)
}

pub fn closure_example() -> impl Fn(i32) -> i32 {
    |x| x * 2
}
