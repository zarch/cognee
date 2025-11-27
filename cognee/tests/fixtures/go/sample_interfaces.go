package main

// Reader interface
type Reader interface {
	Read([]byte) (int, error)
}

// Writer interface
type Writer interface {
	Write([]byte) (int, error)
}

// ReadWriter interface composition
type ReadWriter interface {
	Reader
	Writer
}

// Custom interface with method
type Processor interface {
	Process(data []byte) ([]byte, error)
}

// Implementation of Processor
type StringProcessor struct{}

func (sp StringProcessor) Process(data []byte) ([]byte, error) {
	return data, nil
}

func main() {
	// Test the interfaces
	processor := StringProcessor{}
	_, err := processor.Process([]byte("test"))
	_ = err
}
