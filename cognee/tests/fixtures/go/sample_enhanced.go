package main

import (
	"context"
	"fmt"
	"net/http"
	"os"
	"time"
)

// Constants for application configuration
const (
	AppName    = "MyGoApp"
	Version    = "1.0.0"
	MaxRetries = 3
	Debug      = false
)

// Individual constant
const DefaultTimeout = 30 * time.Second

// Global variables
var (
	GlobalCounter  int64
	GlobalConfig   map[string]string
	StartTime      time.Time
	logger         *os.File
)

// Individual variable
var isProduction = false

// User represents a user in the system
type User struct {
	ID        int64     `json:"id" db:"user_id" validate:"required"`
	Name      string    `json:"name" db:"name" validate:"min=1,max=100"`
	Email     string    `json:"email" db:"email" validate:"email"`
	Password  string    `json:"-" db:"password_hash"` // Hidden from JSON
	CreatedAt time.Time `json:"created_at" db:"created_at"`
	UpdatedAt *time.Time `json:"updated_at,omitempty" db:"updated_at"`
	Tags      []string  `json:"tags,omitempty" db:"tags"`
	Metadata  map[string]interface{} `json:"metadata,omitempty"`
	Active    bool      `json:"active" db:"is_active" validate:"boolean"`
}

// Address represents a user's address
type Address struct {
	Street  string `json:"street" validate:"required"`
	City    string `json:"city" validate:"required"`
	State   string `json:"state" validate:"required"`
	ZipCode string `json:"zip_code" validate:"required"`
	Country string `json:"country" default:"US"`
}

// Request represents a generic request structure
type Request struct {
	Method      string            `json:"method"`
	URL         string            `json:"url"`
	Headers     map[string]string `json:"headers"`
	Body        []byte            `json:"body,omitempty"`
	Timeout     time.Duration     `json:"timeout"`
	QueryParams map[string]string `json:"query_params,omitempty"`
}

// Logger interface for different logging implementations
type Logger interface {
	Info(msg string)
	Error(msg string)
	Debug(msg string)
	Warn(msg string)
}

// Service interface for business logic
type Service interface {
	Process(ctx context.Context, req *Request) (*Response, error)
	Validate(req *Request) error
	Close() error
}

// Response represents a response structure
type Response struct {
	StatusCode int               `json:"status_code"`
	Headers    map[string]string `json:"headers"`
	Body       []byte            `json:"body,omitempty"`
	Duration   time.Duration     `json:"duration_ms"`
	Success    bool              `json:"success"`
	Error      string            `json:"error,omitempty"`
}

// Processor interface for data processing
type Processor interface {
	ProcessData(data []byte) ([]byte, error)
	ValidateSchema(data []byte) error
	GetMetadata() map[string]interface{}
}

// Config holds application configuration
type Config struct {
	Server   ServerConfig   `json:"server" validate:"required"`
	Database DatabaseConfig `json:"database" validate:"required"`
	Logging  LoggingConfig  `json:"logging" validate:"required"`
}

// ServerConfig holds HTTP server configuration
type ServerConfig struct {
	Host         string        `json:"host" validate:"hostname"`
	Port         int           `json:"port" validate:"min=1,max=65535"`
	ReadTimeout  time.Duration `json:"read_timeout" validate:"required"`
	WriteTimeout time.Duration `json:"write_timeout" validate:"required"`
	IdleTimeout  time.Duration `json:"idle_timeout" validate:"required"`
}

// DatabaseConfig holds database connection configuration
type DatabaseConfig struct {
	Driver          string        `json:"driver" validate:"required"`
	DSN             string        `json:"dsn" validate:"required"`
	MaxConnections  int           `json:"max_connections" validate:"min=1"`
	ConnMaxLifetime time.Duration `json:"conn_max_lifetime" validate:"required"`
	ConnMaxIdleTime time.Duration `json:"conn_max_idle_time" validate:"required"`
}

// LoggingConfig holds logging configuration
type LoggingConfig struct {
	Level      string `json:"level" validate:"required,oneof=DEBUG INFO WARN ERROR"`
	Format     string `json:"format" validate:"required,oneof=json text"`
	Output     string `json:"output" validate:"required,oneof=stdout stderr file"`
	MaxSize    int    `json:"max_size" validate:"min=1"`
	MaxBackups int    `json:"max_backups" validate:"min=0"`
	MaxAge     int    `json:"max_age" validate:"min=0"`
	Compress   bool   `json:"compress"`
}

// ErrorHandler interface for error handling
type ErrorHandler interface {
	HandleError(err error) error
	Recover() error
}

// Cache interface for caching
type Cache interface {
	Get(key string) (interface{}, error)
	Set(key string, value interface{}, ttl time.Duration) error
	Delete(key string) error
	Clear() error
}

// Metrics interface for collecting metrics
type Metrics interface {
	IncrementCounter(name string)
	RecordTimer(name string, duration time.Duration)
	SetGauge(name string, value float64)
	RecordHistogram(name string, value float64)
}

// Middleware interface for HTTP middleware
type Middleware interface {
	Handle(next http.Handler) http.Handler
}

// Validator interface for data validation
type Validator interface {
	Validate(data interface{}) error
	ValidateStruct(data interface{}) error
	RegisterValidation(name string, fn func(interface{}) bool) error
}

// Repository interface for data access
type Repository interface {
	GetByID(id int64) (interface{}, error)
	Create(data interface{}) (int64, error)
	Update(id int64, data interface{}) error
	Delete(id int64) error
	List(filter map[string]interface{}, limit, offset int) ([]interface{}, error)
}

// Event interface for event handling
type Event interface {
	GetType() string
	GetData() interface{}
	GetTimestamp() time.Time
	GetSource() string
}

// EventBus interface for event management
type EventBus interface {
	Publish(event Event) error
	Subscribe(eventType string, handler func(Event) error) error
	Unsubscribe(eventType string, handler func(Event) error) error
}

// Main function to demonstrate usage
func main() {
	// Initialize configuration
	config := Config{
		Server: ServerConfig{
			Host:         "localhost",
			Port:         8080,
			ReadTimeout:  30 * time.Second,
			WriteTimeout: 30 * time.Second,
			IdleTimeout:  120 * time.Second,
		},
		Database: DatabaseConfig{
			Driver:          "postgres",
			DSN:             "postgres://user:pass@localhost/db",
			MaxConnections:  10,
			ConnMaxLifetime: time.Hour,
			ConnMaxIdleTime: 30 * time.Minute,
		},
		Logging: LoggingConfig{
			Level:      "INFO",
			Format:     "json",
			Output:     "stdout",
			MaxSize:    100,
			MaxBackups: 3,
			MaxAge:     28,
			Compress:   true,
		},
	}

	// Create user with complex struct tags
	user := User{
		ID:        1,
		Name:      "John Doe",
		Email:     "john@example.com",
		Password:  "hashedpassword",
		CreatedAt: time.Now(),
		Tags:      []string{"admin", "user"},
		Metadata: map[string]interface{}{
			"department": "engineering",
			"role":       "senior",
		},
		Active: true,
	}

	// Demonstrate interface usage
	var logger Logger = &myLogger{level: "INFO"}
	logger.Info("Application started")

	fmt.Printf("User: %+v\n", user)
	fmt.Printf("Config: %+v\n", config)
}

// myLogger is a simple logger implementation
type myLogger struct {
	level string
}

func (l *myLogger) Info(msg string)    { fmt.Printf("[INFO] %s\n", msg) }
func (l *myLogger) Error(msg string)   { fmt.Printf("[ERROR] %s\n", msg) }
func (l *myLogger) Debug(msg string)   { fmt.Printf("[DEBUG] %s\n", msg) }
func (l *myLogger) Warn(msg string)    { fmt.Printf("[WARN] %s\n", msg) }
