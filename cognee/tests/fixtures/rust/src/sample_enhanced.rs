// Rust module system and enhanced language features for Phase 1 testing

mod basic_module {
    pub fn public_function() -> String {
        "Hello from module".to_string()
    }

    fn private_function() {
        println!("Private function");
    }

    pub struct PublicStruct {
        pub field: i32,
        private_field: String,
    }

    const MODULE_CONST: &str = "module constant";
    static mut MODULE_STATIC: i32 = 0;
}

pub mod visibility_module {
    pub fn public_fn() {}
    pub(crate) fn crate_fn() {}
    pub(super) fn super_fn() {}
    fn private_fn() {}

    pub struct PublicStruct;
    pub(crate) struct CrateStruct;
    struct PrivateStruct;
}

mod nested_modules {
    pub mod inner {
        pub mod deeply_nested {
            pub fn deep_function() -> i32 {
                42
            }

            const DEEP_CONST: f64 = std::f64::consts::PI;
        }
    }
}

mod reexports {
    // Define a type for reexport demonstration
    pub struct SomeType;
    pub use SomeType as ReexportedStruct;
}

// Constants and static variables with different visibility
pub const GLOBAL_CONST: &str = "global constant";
const PRIVATE_CONST: i32 = 100;
pub(crate) const CRATE_CONST: bool = true;

pub static mut GLOBAL_STATIC: String = String::new();
static mut PRIVATE_STATIC: u64 = 0;
pub(crate) static mut CRATE_STATIC: f32 = 1.5;

// Attributes for testing
#[derive(Debug, Clone)]
pub struct AttributeStruct {
    #[allow(dead_code)]
    field: i32,
}

// Conditional compilation
#[cfg(test)]
mod test_module {
    #[test]
    fn test_function() {
        assert_eq!(1, 1);
    }
}

fn main() {
    println!("Rust test fixtures compiled successfully!");
}
