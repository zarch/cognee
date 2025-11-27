// TypeScript types - interfaces, enums, type aliases, and generics

// Type aliases
type ID = number | string;
type Status = 'active' | 'inactive' | 'pending';
type UserOrEmployee = User | Employee;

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

// Generic interface
interface Repository {
    findById(id: ID): T | null;
    save(entity: T): T;
    findAll(): T[];
}

// Enum
enum UserRole {
    ADMIN = 'admin',
    USER = 'user',
    MODERATOR = 'moderator',
    GUEST = 'guest'
}

// Generic type alias
type ApiResponse = {
    data: T;
    status: number;
    message: string;
};

// Mapped type
type PartialUser = {
    [K in keyof User]?: User[K];
};

// Conditional type
type NonNullable = T extends null | undefined ? never : T;