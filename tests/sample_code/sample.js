// tests/sample_code/sample.js
/**
 * Sample JavaScript file with intentional bugs and issues.
 * Use this to test the AI Code Reviewer.
 *
 * Issues:
 * 1. XSS vulnerability via innerHTML
 * 2. Using == instead of ===
 * 3. var instead of let/const
 * 4. Callback hell / no async-await
 * 5. No error handling
 * 6. Prototype pollution risk
 * 7. eval() usage
 */

// ❌ SECURITY: XSS vulnerability (CWE-79)
function displayUserMessage(userInput) {
    var container = document.getElementById('messages');
    // ❌ Never set innerHTML with user data! Use textContent instead.
    container.innerHTML = '<div>' + userInput + '</div>';
}

// ❌ BUG: Loose equality can cause unexpected behavior
function checkAge(age) {
    if (age == "18") {  // ❌ Use === for strict comparison
        return "Adult";
    }
    return "Minor";
}

// ❌ READABILITY: Callback hell - deeply nested callbacks
function fetchUserData(userId) {
    fetch('/api/users/' + userId)
        .then(function(response) {
            response.json().then(function(user) {
                fetch('/api/posts/' + user.id)
                    .then(function(postsResponse) {
                        postsResponse.json().then(function(posts) {
                            // Three levels deep - hard to read and maintain
                            console.log(posts);
                        });
                    });
            });
        });
}

// ❌ SECURITY: eval() is dangerous - can execute arbitrary code (CWE-95)
function calculateFromString(expression) {
    return eval(expression);  // ❌ Never use eval() with user input!
}

// ❌ BUG: No null checks - will throw TypeError
function getUserName(user) {
    return user.profile.name.first;  // Crashes if user, profile, or name is null
}

// ❌ PERFORMANCE: Inefficient DOM queries in a loop
function highlightItems() {
    for (var i = 0; i < 100; i++) {
        // ❌ Queries the DOM on every iteration - very slow
        var items = document.querySelectorAll('.item');
        items[i].style.color = 'red';
    }
}

// ❌ SECURITY: Prototype pollution via user-controlled key
function mergeConfig(target, source) {
    for (var key in source) {
        // ❌ Should check for __proto__, constructor, prototype
        target[key] = source[key];
    }
    return target;
}

// ❌ MAINTAINABILITY: Magic numbers with no explanation
function calculateDiscount(price) {
    if (price > 100) {        // ❌ What is 100? Should be a named constant
        return price * 0.15;  // ❌ What is 0.15?
    }
    return price * 0.05;
}
