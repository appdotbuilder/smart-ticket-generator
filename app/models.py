from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from enum import Enum


# Enums for type safety
class TicketStatus(str, Enum):
    PENDING = "pending"
    GENERATED = "generated"
    EXPORTED = "exported"
    ERROR = "error"


class ExportFormat(str, Enum):
    PDF = "pdf"
    PNG = "png"


class FieldType(str, Enum):
    TEXT = "text"
    DATE = "date"
    PRICE = "price"
    QR_CODE = "qr_code"
    IMAGE = "image"


# Persistent models (stored in database)
class TicketBatch(SQLModel, table=True):
    """Represents a batch of tickets uploaded from an XML file"""

    __tablename__ = "ticket_batches"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    filename: str = Field(max_length=255)
    original_xml_path: str = Field(max_length=500)
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow)
    total_tickets: int = Field(ge=0)
    processed_tickets: int = Field(default=0, ge=0)
    status: TicketStatus = Field(default=TicketStatus.PENDING)
    error_message: Optional[str] = Field(default=None, max_length=1000)

    tickets: List["Ticket"] = Relationship(back_populates="batch")


class Ticket(SQLModel, table=True):
    """Individual ticket record parsed from XML"""

    __tablename__ = "tickets"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    ticket_id: str = Field(max_length=100, index=True)
    customer_name: str = Field(max_length=200)
    event_title: str = Field(max_length=300)
    seat_number: str = Field(max_length=50)
    event_datetime: datetime
    venue: str = Field(max_length=200)
    price: Decimal = Field(decimal_places=2)
    batch_id: int = Field(foreign_key="ticket_batches.id")

    # Generated content
    qr_code_data: Optional[str] = Field(default=None, max_length=500)
    generated_image_path: Optional[str] = Field(default=None, max_length=500)
    pdf_path: Optional[str] = Field(default=None, max_length=500)
    png_path: Optional[str] = Field(default=None, max_length=500)

    status: TicketStatus = Field(default=TicketStatus.PENDING)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    batch: TicketBatch = Relationship(back_populates="tickets")


class TicketTemplate(SQLModel, table=True):
    """Template configuration for ticket layout"""

    __tablename__ = "ticket_templates"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    description: str = Field(default="", max_length=500)
    width_cm: Decimal = Field(default=Decimal("10.0"), decimal_places=2)
    height_cm: Decimal = Field(default=Decimal("10.0"), decimal_places=2)
    background_color: str = Field(default="#FFFFFF", max_length=7)
    background_image_path: Optional[str] = Field(default=None, max_length=500)
    is_default: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    field_mappings: List["TemplateFieldMapping"] = Relationship(back_populates="template")


class TemplateFieldMapping(SQLModel, table=True):
    """Maps XML fields to positions on the ticket template"""

    __tablename__ = "template_field_mappings"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    template_id: int = Field(foreign_key="ticket_templates.id")
    field_name: str = Field(max_length=100)  # XML field name
    display_label: str = Field(max_length=100)  # Display label on ticket
    field_type: FieldType = Field(default=FieldType.TEXT)

    # Position and styling
    x_position_cm: Decimal = Field(decimal_places=2)
    y_position_cm: Decimal = Field(decimal_places=2)
    width_cm: Decimal = Field(decimal_places=2)
    height_cm: Decimal = Field(decimal_places=2)

    # Text styling
    font_family: str = Field(default="Arial", max_length=50)
    font_size: int = Field(default=12, ge=1, le=72)
    font_color: str = Field(default="#000000", max_length=7)
    font_bold: bool = Field(default=False)
    font_italic: bool = Field(default=False)
    text_align: str = Field(default="left", max_length=10)  # left, center, right

    # QR Code specific settings
    qr_error_correction: str = Field(default="M", max_length=1)  # L, M, Q, H
    qr_border: int = Field(default=4, ge=0, le=20)

    is_visible: bool = Field(default=True)
    sort_order: int = Field(default=0)

    template: TicketTemplate = Relationship(back_populates="field_mappings")


class XMLFieldMapping(SQLModel, table=True):
    """Maps XML structure to internal field names"""

    __tablename__ = "xml_field_mappings"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    xml_path: str = Field(max_length=200)  # XPath or field path in XML
    internal_field_name: str = Field(max_length=100)
    data_type: str = Field(default="string", max_length=20)  # string, datetime, decimal, integer
    date_format: Optional[str] = Field(default=None, max_length=50)  # For datetime fields
    is_required: bool = Field(default=True)
    default_value: Optional[str] = Field(default=None, max_length=200)
    validation_pattern: Optional[str] = Field(default=None, max_length=500)  # Regex pattern


class ExportJob(SQLModel, table=True):
    """Tracks export jobs for tickets"""

    __tablename__ = "export_jobs"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    batch_id: Optional[int] = Field(default=None, foreign_key="ticket_batches.id")
    ticket_ids: List[int] = Field(default=[], sa_column=Column(JSON))  # List of ticket IDs to export
    export_format: ExportFormat
    template_id: int = Field(foreign_key="ticket_templates.id")

    # Export settings
    output_path: Optional[str] = Field(default=None, max_length=500)
    zip_archive_path: Optional[str] = Field(default=None, max_length=500)

    # Job tracking
    status: TicketStatus = Field(default=TicketStatus.PENDING)
    progress: int = Field(default=0, ge=0, le=100)  # Percentage complete
    error_message: Optional[str] = Field(default=None, max_length=1000)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)


# Non-persistent schemas (for validation, forms, API requests/responses)
class TicketCreate(SQLModel, table=False):
    """Schema for creating a ticket from XML data"""

    ticket_id: str = Field(max_length=100)
    customer_name: str = Field(max_length=200)
    event_title: str = Field(max_length=300)
    seat_number: str = Field(max_length=50)
    event_datetime: datetime
    venue: str = Field(max_length=200)
    price: Decimal = Field(decimal_places=2)
    batch_id: int


class TicketUpdate(SQLModel, table=False):
    """Schema for updating ticket information"""

    customer_name: Optional[str] = Field(default=None, max_length=200)
    event_title: Optional[str] = Field(default=None, max_length=300)
    seat_number: Optional[str] = Field(default=None, max_length=50)
    event_datetime: Optional[datetime] = Field(default=None)
    venue: Optional[str] = Field(default=None, max_length=200)
    price: Optional[Decimal] = Field(default=None, decimal_places=2)
    status: Optional[TicketStatus] = Field(default=None)


class TicketBatchCreate(SQLModel, table=False):
    """Schema for creating a ticket batch"""

    filename: str = Field(max_length=255)
    original_xml_path: str = Field(max_length=500)
    total_tickets: int = Field(ge=0)


class TemplateFieldMappingCreate(SQLModel, table=False):
    """Schema for creating field mappings"""

    field_name: str = Field(max_length=100)
    display_label: str = Field(max_length=100)
    field_type: FieldType = Field(default=FieldType.TEXT)
    x_position_cm: Decimal = Field(decimal_places=2)
    y_position_cm: Decimal = Field(decimal_places=2)
    width_cm: Decimal = Field(decimal_places=2)
    height_cm: Decimal = Field(decimal_places=2)
    font_family: str = Field(default="Arial", max_length=50)
    font_size: int = Field(default=12, ge=1, le=72)
    font_color: str = Field(default="#000000", max_length=7)
    font_bold: bool = Field(default=False)
    font_italic: bool = Field(default=False)
    text_align: str = Field(default="left", max_length=10)
    qr_error_correction: str = Field(default="M", max_length=1)
    qr_border: int = Field(default=4, ge=0, le=20)
    is_visible: bool = Field(default=True)
    sort_order: int = Field(default=0)


class TemplateCreate(SQLModel, table=False):
    """Schema for creating ticket templates"""

    name: str = Field(max_length=100)
    description: str = Field(default="", max_length=500)
    width_cm: Decimal = Field(default=Decimal("10.0"), decimal_places=2)
    height_cm: Decimal = Field(default=Decimal("10.0"), decimal_places=2)
    background_color: str = Field(default="#FFFFFF", max_length=7)
    background_image_path: Optional[str] = Field(default=None, max_length=500)
    is_default: bool = Field(default=False)


class ExportJobCreate(SQLModel, table=False):
    """Schema for creating export jobs"""

    batch_id: Optional[int] = Field(default=None)
    ticket_ids: List[int] = Field(default=[])
    export_format: ExportFormat
    template_id: int


class XMLParseResult(SQLModel, table=False):
    """Schema for XML parsing results"""

    success: bool
    total_records: int
    parsed_records: int
    errors: List[str] = Field(default=[])
    tickets: List[TicketCreate] = Field(default=[])


class TicketPreview(SQLModel, table=False):
    """Schema for ticket preview data"""

    ticket_id: int
    preview_image_base64: str
    template_name: str
    generated_at: datetime


class ExportProgress(SQLModel, table=False):
    """Schema for export progress updates"""

    job_id: int
    status: TicketStatus
    progress: int
    current_ticket: Optional[int] = Field(default=None)
    total_tickets: int
    estimated_time_remaining: Optional[int] = Field(default=None)  # seconds
    error_message: Optional[str] = Field(default=None)
