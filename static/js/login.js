// Load customers on page load
document.addEventListener('DOMContentLoaded', async () => {
    try {
        const response = await fetch('/api/customers');
        const customers = await response.json();
        
        const select = document.getElementById('customerSelect');
        customers.forEach(customer => {
            const option = document.createElement('option');
            option.value = customer.id;
            option.textContent = `${customer.id}. ${customer.name} - ${customer.job} in ${customer.city}`;
            select.appendChild(option);
        });
    } catch (error) {
        console.error('Error loading customers:', error);
    }
});

async function loginAsAdmin() {
    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ role: 'admin' })
        });
        
        const data = await response.json();
        
        if (data.success) {
            window.location.href = data.redirect;
        } else {
            alert('Login failed: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        console.error('Login error:', error);
        alert('Error during login. Please try again.');
    }
}

async function loginAsCustomer() {
    const customerId = document.getElementById('customerSelect').value;
    const password = document.getElementById('customerPassword').value;
    
    if (!customerId) {
        alert('Please select a customer');
        return;
    }
    
    try {
        const response = await fetch('/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                role: 'customer',
                customer_id: parseInt(customerId),
                password: password
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            window.location.href = data.redirect;
        } else {
            alert('Login failed: ' + (data.error || 'Invalid credentials'));
        }
    } catch (error) {
        console.error('Login error:', error);
        alert('Error during login. Please try again.');
    }
}

// Allow Enter key to submit
document.getElementById('customerPassword')?.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        loginAsCustomer();
    }
});

