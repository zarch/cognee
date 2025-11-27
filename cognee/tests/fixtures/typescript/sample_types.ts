// TypeScript-specific features: interfaces, types, enums, generics

// Interface with various property types
interface Person {
    readonly id: number;
    name: string;
    age: number;
    email?: string; // Optional property
    hobbies: string[]; // Array property
    metadata: Record<string, any>; // Index signature
}

// Interface extending another interface
interface Employee extends Person {
    employeeId: string;
    department: Department;
    salary: number;
    manager?: Employee;
    subordinates: Employee[];
}

// Interface with method signatures
interface Calculator {
    add(a: number, b: number): number;
    subtract(a: number, b: number): number;
    multiply(a: number, b: number): number;
    divide(a: number, b: number): number;
}

// Interface with call signature
interface Stringify {
    (value: any): string;
}

// Interface with construct signature
interface Constructor {
    new(...args: any[]): any;
}

// Type aliases
type ID = string | number;
type Optional = T | undefined;
type Nullable = T | null;
type JsonValue = string | number | boolean | null | JsonArray | JsonObject;
interface JsonArray extends Array<JsonValue> {}
interface JsonObject {
    [key: string]: JsonValue;
}

// Union types
type Status = 'active' | 'inactive' | 'pending' | 'archived';
type Priority = 'low' | 'medium' | 'high' | 'critical';
type EventType = 'click' | 'focus' | 'blur' | 'submit' | 'load';

// Intersection types
type User = Person & {
    loginCredentials: LoginCredentials;
    preferences: UserPreferences;
};

type LoginCredentials = {
    username: string;
    password: string;
};

type UserPreferences = {
    theme: 'light' | 'dark';
    notifications: boolean;
    language: string;
};

// Conditional types
type NonNullable = T extends null | undefined ? never : T;
type Flatten = T extends Array<infer U> ? U : T;

// Mapped types
type Partial = {
    [P in keyof T]?: T[P];
};

type Required = {
    [P in keyof T]-?: T[P];
};

type Readonly = {
    readonly [P in keyof T]: T[P];
};

type Pick<T, K extends keyof T> = {
    [P in K]: T[P];
};

type Omit<T, K extends keyof T> = Pick<T, Exclude<keyof T, K>>;

// Template literal types
type EventName = `on${Capitalize<EventType>}`;
type EventHandler = (event: Event) => void;

// Enums
enum Department {
    ENGINEERING = 'engineering',
    MARKETING = 'marketing',
    SALES = 'sales',
    HR = 'human_resources',
    FINANCE = 'finance'
}

enum UserRole {
    ADMIN,
    USER,
    MODERATOR,
    GUEST
}

enum HttpStatus {
    OK = 200,
    CREATED = 201,
    BAD_REQUEST = 400,
    UNAUTHORIZED = 401,
    FORBIDDEN = 403,
    NOT_FOUND = 404,
    INTERNAL_SERVER_ERROR = 500
}

enum Direction {
    NORTH = 'N',
    SOUTH = 'S',
    EAST = 'E',
    WEST = 'W'
}

// Generic interfaces
interface Repository {
    findById(id: ID): Promise<T | null>;
    save(entity: T): Promise<T>;
    update(id: ID, updates: Partial<T>): Promise<T>;
    delete(id: ID): Promise<boolean>;
    findAll(filter?: Partial<T>): Promise<T[]>;
}

interface PaginatedResult {
    items: T[];
    total: number;
    page: number;
    pageSize: number;
    hasNext: boolean;
    hasPrev: boolean;
}

interface ApiClient {
    get<T>(endpoint: string, params?: Record<string, any>): Promise<T>;
    post<T>(endpoint: string, data: any): Promise<T>;
    put<T>(endpoint: string, data: any): Promise<T>;
    delete<T>(endpoint: string): Promise<T>;
}

// Generic classes
class EventEmitter {
    private listeners: Map<string, Array<(data: any) => void>> = new Map();
    
    public on(event: string, listener: (data: any) => void): void {
        if (!this.listeners.has(event)) {
            this.listeners.set(event, []);
        }
        this.listeners.get(event)!.push(listener);
    }
    
    public emit(event: string, data?: T): void {
        const eventListeners = this.listeners.get(event);
        if (eventListeners) {
            eventListeners.forEach(listener => listener(data));
        }
    }
    
    public off(event: string, listener: (data: any) => void): void {
        const eventListeners = this.listeners.get(event);
        if (eventListeners) {
            const index = eventListeners.indexOf(listener);
            if (index > -1) {
                eventListeners.splice(index, 1);
            }
        }
    }
}

// Generic functions
function createRepository<T extends { id: ID }>(
    entityName: string
): Repository {
    return {
        async findById(id: ID): Promise<T | null> {
            // Implementation
            return null;
        },
        async save(entity: T): Promise<T> {
            // Implementation
            return entity;
        },
        async update(id: ID, updates: Partial<T>): Promise<T> {
            // Implementation
            return {} as T;
        },
        async delete(id: ID): Promise<boolean> {
            // Implementation
            return true;
        },
        async findAll(filter?: Partial<T>): Promise<T[]> {
            // Implementation
            return [];
        }
    };
}

// Generic function with constraints
function merge<T extends object, U extends object>(obj1: T, obj2: U): T & U {
    return { ...obj1, ...obj2 };
}

// Generic function with multiple type parameters
function zip<K, V>(keys: K[], values: V[]): Map<K, V> {
    const map = new Map<K, V>();
    for (let i = 0; i < Math.min(keys.length, values.length); i++) {
        map.set(keys[i], values[i]);
    }
    return map;
}

// Namespace
namespace Validation {
    export interface Validator {
        validate(value: any): boolean;
        getMessage(): string;
    }
    
    export class RequiredValidator implements Validator {
        validate(value: any): boolean {
            return value !== null && value !== undefined && value !== '';
        }
        
        getMessage(): string {
            return 'This field is required';
        }
    }
    
    export class EmailValidator implements Validator {
        validate(value: any): boolean {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            return emailRegex.test(value);
        }
        
        getMessage(): string {
            return 'Invalid email format';
        }
    }
    
    export function validateField<T>(
        value: any,
        validators: Validator[]
    ): { isValid: boolean; errors: string[] } {
        const errors = validators
            .filter(validator => !validator.validate(value))
            .map(validator => validator.getMessage());
        
        return {
            isValid: errors.length === 0,
            errors
        };
    }
}

// Module declaration
declare module 'lodash' {
    export function get(object: any, path: string, defaultValue?: any): any;
    export function set(object: any, path: string, value: any): any;
    export function merge(object: any, ...sources: any[]): any;
}

// Type assertion and type guards
function isString(value: unknown): value is string {
    return typeof value === 'string';
}

function isNumber(value: unknown): value is number {
    return typeof value === 'number' && !isNaN(value);
}

function processValue(value: unknown): string {
    if (isString(value)) {
        return value.toUpperCase();
    } else if (isNumber(value)) {
        return value.toString();
    } else {
        return String(value);
    }
}

// Utility types
type OptionalExcept<T, K extends keyof T> = Partial<T> & Pick<T, K>;
type DeepPartial = {
    [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P];
};