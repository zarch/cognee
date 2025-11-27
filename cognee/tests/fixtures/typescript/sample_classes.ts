// TypeScript classes, inheritance, and advanced object patterns

// Type definitions needed for this file
type ID = number | string;

// Basic TypeScript class with comprehensive typing
class Vehicle {
    // Property declarations with visibility modifiers and types
    public make: string;
    public model: string;
    public year: number;
    protected mileage: number;
    private vin: string;
    
    // Static property
    static readonly VEHICLE_TYPES = ['car', 'truck', 'motorcycle'] as const;
    
    constructor(make: string, model: string, year: number, vin: string) {
        this.make = make;
        this.model = model;
        this.year = year;
        this.mileage = 0;
        this.vin = vin;
    }
    
    // Method with parameter and return types
    public drive(miles: number): number {
        this.mileage += miles;
        return this.mileage;
    }
    
    // Method with optional parameter
    public getInfo(includeVin: boolean = false): string {
        const baseInfo = `${this.year} ${this.make} ${this.model}`;
        return includeVin ? `${baseInfo} (${this.vin})` : baseInfo;
    }
    
    // Protected method
    protected validateVin(): boolean {
        return this.vin.length === 17;
    }
    
    // Static method with type parameters
    public static createFromVin<T extends Vehicle>(
        this: new (vin: string) => T,
        vin: string
    ): T {
        return new this(vin);
    }
    
    // Getter with return type
    get age(): number {
        return new Date().getFullYear() - this.year;
    }
    
    // Setter with parameter type
    set vinNumber(vin: string) {
        if (vin.length === 17) {
            this.vin = vin;
        } else {
            throw new Error('Invalid VIN number');
        }
    }
}

// Interface for vehicle functionality
interface Drivable {
    driveDistance(distance: number): void;
    stop(): void;
    refuel(amount: number): void;
}

// Class implementing interface
class Car extends Vehicle implements Drivable {
    private doors: number;
    private fuel: number = 0;
    
    constructor(
        make: string,
        model: string,
        year: number,
        vin: string,
        doors: number = 4
    ) {
        super(make, model, year, vin);
        this.doors = doors;
    }
    
    // Implement interface methods - fix inheritance conflict
    public driveDistance(distance: number): void {
        const milesDriven = super.drive(distance);
        this.fuel -= distance / 20; // Assume 20 mpg
    }
    
    public stop(): void {
        console.log('Car stopped');
    }
    
    public refuel(amount: number): void {
        this.fuel = Math.min(100, this.fuel + amount);
    }
    
    // Method override with proper modifier
    public override getInfo(): string {
        return `${super.getInfo()} (${this.doors} doors)`;
    }
    
    // Getter
    get fuelLevel(): number {
        return this.fuel;
    }
}

// Abstract class
abstract class DatabaseConnection {
    protected config: ConnectionConfig;
    protected connected: boolean = false;
    
    constructor(config: ConnectionConfig) {
        this.config = config;
    }
    
    // Abstract method
    abstract connect(): Promise<void>;
    abstract query<T>(sql: string, params?: any[]): Promise<T[]>;
    
    // Concrete method
    public disconnect(): Promise<void> {
        this.connected = false;
        return Promise.resolve();
    }
    
    // Protected method
    protected validateConnection(): boolean {
        return this.connected;
    }
}

// Interface for database configuration
interface ConnectionConfig {
    host: string;
    port: number;
    database: string;
    username: string;
    password: string;
}

// Concrete class extending abstract class
class PostgreSQLConnection extends DatabaseConnection {
    private client: any = null; // In real scenario, this would be PostgreSQL client
    
    constructor(config: ConnectionConfig) {
        super(config);
    }
    
    // Implement abstract method
    public async connect(): Promise<void> {
        // Simulate connection
        this.connected = true;
        console.log(`Connected to PostgreSQL at ${this.config.host}:${this.config.port}`);
    }
    
    public async query<T>(sql: string, params?: any[]): Promise<T[]> {
        if (!this.connected) {
            throw new Error('Not connected to database');
        }
        
        // Simulate query execution
        console.log(`Executing: ${sql}`, params);
        return [] as T[];
    }
}

// Generic repository class
class Repository<T> {
    private items: Map<ID, T> = new Map();
    
    constructor(private readonly entityName: string) {}
    
    public async findById(id: ID): Promise<T | null> {
        return this.items.get(id) || null;
    }
    
    public async findAll(): Promise<T[]> {
        return Array.from(this.items.values());
    }
    
    public async save(entity: T & { id: ID }): Promise<T> {
        this.items.set(entity.id, entity);
        return entity;
    }
    
    public async delete(id: ID): Promise<boolean> {
        return this.items.delete(id);
    }
}

// Decorator function (TypeScript decorator)
function log(target: any, propertyName: string, descriptor: PropertyDescriptor): PropertyDescriptor | void {
    const method = descriptor.value;
    
    descriptor.value = function (...args: any[]) {
        console.log(`Calling ${propertyName} with args:`, args);
        const result = method.apply(this, args);
        console.log(`${propertyName} returned:`, result);
        return result;
    };
    
    return descriptor;
}

// Class with simplified logging (without complex decorators)
class UserService {
    public createUser(name: string, email: string): Promise<User> {
        console.log(`Creating user: ${name}, ${email}`);
        return Promise.resolve({
            id: 1,
            name,
            email,
            createdAt: new Date()
        } as User);
    }
    
    public getUser(id: number): Promise<User | null> {
        console.log(`Getting user: ${id}`);
        return Promise.resolve(null);
    }
}

// Interface for User
interface User {
    id: number;
    name: string;
    email: string;
    createdAt: Date;
}
