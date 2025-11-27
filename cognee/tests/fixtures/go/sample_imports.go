package main

import (
	"fmt"
	"net/http"
	alias "strings"
	_ "database/sql"  // Blank import
	. "math"          // Dot import
)

func handler(w http.ResponseWriter, r *http.Request) {
	fmt.Fprintln(w, "Hello")
	// Use the aliased strings import to avoid unused import error
	_ = alias.ToLower("TEST")
	// Use the dot import to avoid unused import error  
	_ = Abs(-1)
}

func main() {
	// Test the handler function
	fmt.Println("Testing imports...")
}
