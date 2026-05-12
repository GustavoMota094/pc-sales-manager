from django.db import models

class Lot(models.Model):
    """Represents a bulk purchase of parts."""
    supplier = models.CharField(max_length=100, help_text="e.g., AliExpress, Local Seller, eBay")
    purchase_date = models.DateField()
    total_cost = models.DecimalField(max_digits=10, decimal_places=2)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Lot #{self.id} - {self.supplier} (${self.total_cost})"

class Part(models.Model):
    """Represents an individual component (RAM, SSD, etc.)."""
    
    CATEGORY_CHOICES =[
        ('CPU', 'Processor'),
        ('MOBO', 'Motherboard'),
        ('RAM', 'Memory RAM'),
        ('SSD', 'Storage (SSD/HDD)'),
        ('GPU', 'Video Card'),
        ('PSU', 'Power Supply'),
        ('CASE', 'Case'),
        ('OTHER', 'Other'),
    ]
    
    CONDITION_CHOICES =[
        ('UNTESTED', 'Untested'),
        ('WORKING', 'Working'),
        ('DEFECTIVE', 'Defective'),
    ]

    STATUS_CHOICES =[
        ('AVAILABLE', 'Available'),
        ('IN_BUILD', 'In Build (Reserved)'),
        ('SOLD', 'Sold'),
    ]

    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name='parts')
    name = models.CharField(max_length=200, help_text="e.g., Kingston Fury 8GB DDR4")
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='UNTESTED')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')
    
    # Financial fields
    estimated_market_value = models.DecimalField(max_digits=10, decimal_places=2, help_text="Estimated price if sold individually")
    
    # This field will be calculated later by our custom logic, distributing the Lot's total cost
    allocated_cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Calculated automatically based on the lot's working parts")

    def __str__(self):
        return f"{self.get_category_display()} - {self.name}"

class Build(models.Model):
    """Represents a fully assembled PC."""
    STATUS_CHOICES =[
        ('BUILDING', 'Building'),
        ('COMPLETED', 'Completed'),
        ('SOLD', 'Sold'),
    ]
    
    name = models.CharField(max_length=200, help_text="e.g., Budget Gaming PC Ryzen 5")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='BUILDING')
    
    # Many-to-Many relationship because one Build has many Parts, and theoretically, a Part could be swapped out
    parts = models.ManyToManyField(Part, related_name='builds', limit_choices_to={'status': 'AVAILABLE'})
    
    suggested_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)

    @property
    def total_cost(self):
        # Dynamically sums the allocated cost of all parts currently in this build
        return sum(part.allocated_cost for part in self.parts.all() if part.allocated_cost)

    def __str__(self):
        return self.name

class Sale(models.Model):
    """Tracks financial metrics for a sold Build or individual Part."""
    date = models.DateField(auto_now_add=True)
    
    # A sale can be either a full PC (Build) OR a single Part
    build = models.ForeignKey(Build, on_delete=models.SET_NULL, null=True, blank=True)
    part = models.ForeignKey(Part, on_delete=models.SET_NULL, null=True, blank=True)
    
    gross_amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Total money received from the customer")
    platform_fees = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="e.g., Mercado Livre/OLX fees")
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)

    @property
    def net_profit(self):
        total_costs = self.platform_fees + self.shipping_cost
        if self.build:
            total_costs += self.build.total_cost
        elif self.part:
            total_costs += self.part.allocated_cost
        return self.gross_amount - total_costs

    def __str__(self):
        item = self.build.name if self.build else self.part.name
        return f"Sale: {item} - Profit: ${self.net_profit}"
    