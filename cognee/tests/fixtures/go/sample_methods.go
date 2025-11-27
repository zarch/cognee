package main

// Simple User struct
type User struct {
	Name string
	Age  int
}

func (u *User) GetName() string {
	return u.Name
}

func (u User) GetAge() int {
	return u.Age
}

type Counter struct {
	count int
}

func (c *Counter) Increment() {
	c.count++
}

func (c *Counter) Value() int {
	return c.count
}

func main() {
	// Test the structs
	user := User{Name: "John", Age: 30}
	counter := Counter{}
	
	_ = user.GetName()
	_ = user.GetAge()
	_ = counter.Value()
}
