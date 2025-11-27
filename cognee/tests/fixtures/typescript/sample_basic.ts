// Basic TypeScript language constructs with type annotations

function greet(name: string): string {
    return `Hello, ${name}!`;
}

function add(a: number, b: number): number {
    return a + b;
}

// Arrow function with types
const multiply = (x: number, y: number): number => x * y;

// Function with optional parameter
function createUser(name: string, age?: number): { name: string; age?: number } {
    return { name, age };
}

// Function with rest parameter
function sum(...numbers: number[]): number {
    return numbers.reduce((total, num) => total + num, 0);
}

// Class with TypeScript features
class User {
    // Property declarations with types
    private id: number;
    public name: string;
    protected email: string;
    readonly createdAt: Date;
    
    // Constructor with parameter properties
    constructor(
        id: number,
        public username: string,
        email: string
    ) {
        this.id = id;
        this.name = username; // Fix: assign the username parameter
        this.email = email;
        this.createdAt = new Date();
    }
    
    // Method with return type
    public getInfo(): string {
        return `${this.name} (${this.email})`;
    }
    
    // Private method
    private validateEmail(): boolean {
        return this.email.includes('@');
    }
    
    // Getter with type annotation
    get displayName(): string {
        return `@${this.username}`;
    }
    
    // Static method with types
    static createGuest(): User {
        return new User(0, 'guest', 'guest@example.com');
    }
}

// Interface definition
interface Person {
    name: string;
    age: number;
    email?: string; // Optional property
    readonly id: number; // Readonly property
}

// Interface extending another interface
interface Employee extends Person {
    department: string;
    salary: number;
    manager?: Employee;
}

// Type alias
type ID = number | string;
type Status = 'active' | 'inactive' | 'pending';
type UserOrEmployee = User | Employee;

// Enum
enum UserRole {
    ADMIN = 'admin',
    USER = 'user',
    MODERATOR = 'moderator',
    GUEST = 'guest'
}

// Generic class
class Container<T> {
    private items: T[] = [];
    
    constructor(initialItems: T[] = []) {
        this.items = initialItems;
    }
    
    public addItem(item: T): void {
        this.items.push(item);
    }
    
    public getItem(index: number): T | undefined {
        return this.items[index];
    }
    
    public getAllItems(): ReadonlyArray<T> {
        return this.items;
    }
}

// Generic function
function firstElement<T>(arr: T[]): T | undefined {
    return arr[0];
}

// Generic interface
interface Repository<T> {
    findById(id: ID): T | null;
    save(entity: T): T;
    findAll(): T[];
}

// Type assertion
const someValue: unknown = "hello world";
const strLength: number = (someValue as string).length;
