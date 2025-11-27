package main

import "time"

// Basic interface
type Reader interface {
    Read([]byte) (int, error)
}

// Interface with multiple methods
type Writer interface {
    Write([]byte) (int, error)
    Close() error
}

// Interface composition - embedded interfaces
type ReadWriter interface {
    Reader  // Embedded interface
    Writer  // Embedded interface
    Flush() error // Additional method
}

// Complex interface with detailed method signatures
type DataProcessor interface {
    // Method with multiple parameters and named returns
    Process(input []byte, options map[string]interface{}) (result []byte, err error)
    
    // Method with variadic parameters
    Transform(data []byte, operations ...func([]byte) []byte) []byte
    
    // Generic-style method (before Go 1.18)
    Reset() interface{}
}

// Struct with fields
type User struct {
    ID        int64     `json:"id"`
    Name      string    `json:"name"`
    Email     string    `json:"email"`
    Address   *Address  // Embedded struct pointer
    Tags      []string  // Slice field
    CreatedAt time.Time // Time field
    Metadata  map[string]interface{} // Map field
}

// Embedded struct
type Address struct {
    Street  string
    City    string
    Country string
}

// Generic-style container (Go 1.18+)
type Container struct {
    items []interface{}
}

// Methods implementing interfaces
func (f *File) Read(p []byte) (n int, err error) {
    // Implementation
    return 0, nil
}

func (f *File) Write(p []byte) (n int, err error) {
    // Implementation  
    return 0, nil
}

func (f *File) Close() error {
    // Implementation
    return nil
}

// File implements ReadWriter interface implicitly
type File struct {
    path string
}

func main() {
    user := User{
        ID:   1,
        Name: "John",
    }
    _ = user
}
