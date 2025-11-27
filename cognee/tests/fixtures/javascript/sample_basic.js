// Basic JavaScript language constructs

function greet(name) {
    return `Hello, ${name}!`;
}

function add(a, b) {
    return a + b;
}

class User {
    constructor(name, email) {
        this.name = name;
        this.email = email;
    }
    
    getName() {
        return this.name;
    }
    
    setEmail(email) {
        this.email = email;
    }
    
    static createDefault() {
        return new User('Anonymous', 'user@example.com');
    }
}

// Traditional function expression
const multiply = function(x, y) {
    return x * y;
};

// Arrow functions
const subtract = (x, y) => x - y;
const square = x => x * x;
const logMessage = message => {
    console.log(message);
    return message;
};

// Variable declarations
let counter = 0;
const PI = 3.14159;
var isValid = true;