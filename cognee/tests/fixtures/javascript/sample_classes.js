// Class definitions, inheritance, and advanced object patterns

// Basic ES6 class
class Vehicle {
    constructor(make, model, year) {
        this.make = make;
        this.model = model;
        this.year = year;
        this._mileage = 0;
    }
    
    drive(miles) {
        this._mileage += miles;
        return this._mileage;
    }
    
    getInfo() {
        return `${this.year} ${this.make} ${this.model}`;
    }
    
    static classify(vehicle) {
        if (vehicle.make.toLowerCase().includes('tesla')) {
            return 'Electric';
        }
        return 'Gasoline';
    }
}

// Class inheritance
class Car extends Vehicle {
    constructor(make, model, year, doors = 4) {
        super(make, model, year);
        this.doors = doors;
    }
    
    openTrunk() {
        return 'Trunk opened';
    }
    
    getInfo() {
        return `${super.getInfo()} (${this.doors} doors)`;
    }
}

// Electric vehicle with multiple inheritance pattern
class ElectricCar extends Car {
    constructor(make, model, year, doors, batteryCapacity) {
        super(make, model, year, doors);
        this.batteryCapacity = batteryCapacity;
        this._chargeLevel = 100;
    }
    
    charge(chargeAmount) {
        this._chargeLevel = Math.min(100, this._chargeLevel + chargeAmount);
        return this._chargeLevel;
    }
    
    drive(miles) {
        const efficiency = this.batteryCapacity / 100;
        this._chargeLevel -= (miles / efficiency);
        return super.drive(miles);
    }
    
    getChargeLevel() {
        return `${this._chargeLevel.toFixed(1)}%`;
    }
}

// Class with static properties and methods
class MathUtils {
    static PI = 3.14159265359;
    
    static circleArea(radius) {
        return this.PI * radius * radius;
    }
    
    static clamp(value, min, max) {
        return Math.max(min, Math.min(max, value));
    }
}

// Mixin pattern
const Timestamped = {
    addTimestamp() {
        this.createdAt = new Date();
        this.updatedAt = new Date();
    },
    
    updateTimestamp() {
        this.updatedAt = new Date();
    }
};

const Validated = {
    validate() {
        return this.name && this.name.length > 0;
    }
};

// Class using mixins
class Product {
    constructor(name, price) {
        this.name = name;
        this.price = price;
        Object.assign(this, Timestamped, Validated);
        this.addTimestamp();
    }
}

// Abstract-like class pattern
class DatabaseConnection {
    constructor(config) {
        if (this.constructor === DatabaseConnection) {
            throw new Error('DatabaseConnection is abstract');
        }
        this.config = config;
        this.connected = false;
    }
    
    async connect() {
        throw new Error('connect() must be implemented by subclass');
    }
    
    async disconnect() {
        this.connected = false;
    }
    
    async query(sql) {
        if (!this.connected) {
            throw new Error('Not connected to database');
        }
        throw new Error('query() must be implemented by subclass');
    }
}

class MySQLConnection extends DatabaseConnection {
    constructor(config) {
        super(config);
    }
    
    async connect() {
        // MySQL-specific connection logic
        this.connected = true;
    }
    
    async query(sql) {
        // MySQL-specific query logic
        return `MySQL executed: ${sql}`;
    }
}

// Class with private fields (ES2022)
class BankAccount {
    #balance;
    #owner;
    
    constructor(owner, initialBalance = 0) {
        this.#owner = owner;
        this.#balance = initialBalance;
    }
    
    deposit(amount) {
        if (amount > 0) {
            this.#balance += amount;
            return true;
        }
        return false;
    }
    
    withdraw(amount) {
        if (amount > 0 && this.#balance >= amount) {
            this.#balance -= amount;
            return true;
        }
        return false;
    }
    
    getBalance() {
        return this.#balance;
    }
    
    getOwner() {
        return this.#owner;
    }
}