// static/js/unfold_custom.js

/**
 * Custom JavaScript for Unfold Admin
 * This file is loaded after Unfold's main scripts
 */

// Sanitize stale localStorage entries immediately (before Alpine persist loads)
try {
    var themeValue = localStorage.getItem('theme');
    if (themeValue) {
        try {
            JSON.parse(themeValue);
        } catch (e) {
            localStorage.removeItem('theme');
            console.log('Cleaned up stale theme localStorage entry');
        }
    }
} catch (e) {
    console.warn('Could not access localStorage for cleanup');
}

document.addEventListener('DOMContentLoaded', function() {
    console.log('Unfold Admin initialized successfully');
    
    // Auto-focus on username field
    var usernameField = document.querySelector('#id_username');
    if (usernameField) {
        setTimeout(function() {
            usernameField.focus();
        }, 100);
    }
    
    // Add confirmation dialog to delete actions
    var deleteButtons = document.querySelectorAll('.delete-button');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to delete this item?')) {
                e.preventDefault();
            }
        });
    });
    
    // Toggle password visibility
    var passwordField = document.querySelector('#id_password');
    if (passwordField) {
        var toggleButton = document.createElement('button');
        toggleButton.type = 'button';
        toggleButton.textContent = 'Show Password';
        toggleButton.className = 'password-toggle';
        toggleButton.style.cssText = 'margin-top: 0.5rem; background: none; border: none; color: #4F46E5; cursor: pointer; font-size: 0.875rem;';
        passwordField.parentNode.appendChild(toggleButton);
        
        toggleButton.addEventListener('click', function() {
            var type = passwordField.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordField.setAttribute('type', type);
            this.textContent = type === 'password' ? 'Show Password' : 'Hide Password';
        });
    }
});