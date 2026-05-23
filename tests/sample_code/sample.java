// tests/sample_code/sample.java
/**
 * Sample Java file with intentional bugs and issues.
 * Use this to test the AI Code Reviewer.
 *
 * Issues:
 * 1. NullPointerException risk
 * 2. Resource leak (unclosed connection)
 * 3. String concatenation in SQL (injection risk)
 * 4. Catching generic Exception
 * 5. Public fields (should be private with getters)
 * 6. No input validation
 */

import java.sql.*;
import java.util.ArrayList;
import java.util.List;

public class UserManager {

    // ❌ DESIGN: Public fields break encapsulation - should be private
    public String dbUrl = "jdbc:mysql://localhost:3306/mydb";
    public String dbUser = "root";
    // ❌ SECURITY: Hardcoded password (CWE-798)
    public String dbPassword = "password123";

    // ❌ SECURITY: SQL Injection via string concatenation (CWE-89)
    public String getUserById(String userId) {
        Connection conn = null;
        try {
            conn = DriverManager.getConnection(dbUrl, dbUser, dbPassword);
            Statement stmt = conn.createStatement();
            // ❌ Never concatenate user input into SQL!
            String query = "SELECT * FROM users WHERE id = " + userId;
            ResultSet rs = stmt.executeQuery(query);
            if (rs.next()) {
                return rs.getString("name");
            }
        } catch (Exception e) {
            // ❌ BUG: Catching generic Exception hides real errors
            // ❌ BUG: Swallowing the exception - no logging!
            e.printStackTrace();
        } finally {
            // ❌ BUG: conn might not be closed if exception in finally block
            try { conn.close(); } catch (Exception e) {}  // NullPointerException if conn is null!
        }
        return null;
    }

    // ❌ BUG: NullPointerException risk - no null check
    public int getNameLength(String name) {
        // Crashes if name is null
        return name.length();
    }

    // ❌ PERFORMANCE: String concatenation in a loop is O(n²)
    public String buildCsv(List<String> items) {
        String result = "";
        for (String item : items) {
            // ❌ Creates a new String object on every iteration
            result += item + ",";  // Use StringBuilder instead
        }
        return result;
    }

    // ❌ BUG: Integer overflow for large inputs
    public long calculateFactorial(int n) {
        int result = 1;  // ❌ Should be long for large n
        for (int i = 1; i <= n; i++) {
            result *= i;  // Overflow when n > 12!
        }
        return result;
    }

    // ❌ MAINTAINABILITY: Method does too many things (violates SRP)
    public void processAndSendUser(String userId) {
        // Fetches from DB, transforms data, and sends email all in one method
        String name = getUserById(userId);
        String email = name + "@example.com";  // ❌ This is nonsensical logic
        System.out.println("Sending email to: " + email);
        // Imagine 100 more lines of mixed concerns here...
    }
}
