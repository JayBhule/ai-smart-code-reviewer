// tests/sample_code/sample.cpp
/**
 * Sample C++ file with intentional bugs and issues.
 * Use this to test the AI Code Reviewer.
 *
 * Issues:
 * 1. Buffer overflow vulnerability
 * 2. Memory leak (no delete)
 * 3. Use of gets() - unsafe function
 * 4. Integer overflow
 * 5. Dangling pointer
 * 6. Array out-of-bounds access
 */

#include <iostream>
#include <cstring>
#include <cstdlib>

// ❌ SECURITY: Buffer overflow vulnerability (CWE-120)
void copyUserInput(const char* input) {
    char buffer[10];
    // ❌ strcpy doesn't check bounds - will overflow if input > 9 chars!
    strcpy(buffer, input);
    std::cout << "Buffer: " << buffer << std::endl;
}

// ❌ SECURITY: gets() is so dangerous it was REMOVED from C11 (CWE-120)
void readInput() {
    char name[50];
    // ❌ gets() has no bounds checking - classic buffer overflow
    gets(name);  // Use fgets(name, sizeof(name), stdin) instead
    std::cout << "Name: " << name << std::endl;
}

// ❌ BUG: Memory leak - allocated memory never freed (CWE-401)
int* createArray(int size) {
    int* arr = new int[size];
    for (int i = 0; i < size; i++) {
        arr[i] = i * 2;
    }
    return arr;  // Caller must remember to delete[] - but there's no documentation!
}

// ❌ BUG: Dangling pointer - returning pointer to local variable (CWE-562)
int* getDanglingPointer() {
    int localVar = 42;
    return &localVar;  // ❌ localVar is destroyed when function returns!
}

// ❌ BUG: Integer overflow - multiplying large values
long calculateArea(int width, int height) {
    // ❌ If width and height are large (e.g., 100000 each),
    // int multiplication overflows before being stored as long!
    return width * height;  // Should cast first: return (long)width * height;
}

// ❌ BUG: Array out of bounds
void accessArray() {
    int arr[5] = {1, 2, 3, 4, 5};
    for (int i = 0; i <= 5; i++) {  // ❌ Loop goes to index 5, but valid is 0-4!
        std::cout << arr[i] << " ";
    }
}

// ❌ DESIGN: Using raw pointers instead of smart pointers
class ResourceManager {
public:
    int* data;

    ResourceManager(int size) {
        data = new int[size];  // ❌ Should use std::unique_ptr<int[]>
    }

    // ❌ BUG: No destructor - memory leak when object is destroyed
    // Missing: ~ResourceManager() { delete[] data; }

    // ❌ BUG: No copy constructor - double-free if object is copied
};

int main() {
    // Test buffer overflow (DANGEROUS - don't run with long input!)
    copyUserInput("hello");  // OK
    // copyUserInput("this string is way too long for the buffer");  // CRASH

    // Memory leak example
    int* arr = createArray(10);
    std::cout << "Array[0]: " << arr[0] << std::endl;
    // ❌ Missing: delete[] arr;

    // Array bounds violation
    accessArray();

    return 0;
}
