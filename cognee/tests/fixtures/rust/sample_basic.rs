// Basic Rust language constructs

#[allow(dead_code)]
fn main() {
    println!("Hello, Rust!");
}

#[allow(dead_code)]
fn add_numbers(a: i32, b: i32) -> i32 {
    a + b
}

pub struct Calculator {
    result: i32,
}

impl Calculator {
    pub fn new() -> Self {
        Self { result: 0 }
    }
    
    pub fn add(&mut self, value: i32) {
        self.result += value;
    }
    
    pub fn get_result(&self) -> i32 {
        self.result
    }
}

impl Default for Calculator {
    fn default() -> Self {
        Self::new()
    }
}