package main

import "fmt"

func main() {
	fmt.Println("Hello, World!")
}

func add(a, b int) int {
	return a + b
}

// Simple User struct
type User struct {
	Name string
	Age  int
}