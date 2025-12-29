import posixpath
import datetime

from django.conf import settings
from django.utils.module_loading import import_string
from django.db.models.fields.files import FileDescriptor, FieldFile
from django.db.models import Field
from django.utils.encoding import force_str

from .widgets import AjaxImageWidget


class AjaxImageField(Field):
    attr_class = FieldFile
    descriptor_class = FileDescriptor

    def __init__(self, *args, **kwargs):
        self.upload_to = kwargs.pop('upload_to', '')
        storage = kwargs.pop('storage_path', None)
        
        # Исправление для Django 5.x: замена get_storage_class на import_string
        if storage:
            storage_class = import_string(storage)
        else:
            storage_class = import_string(getattr(settings, 'DEFAULT_FILE_STORAGE', 'django.core.files.storage.FileSystemStorage'))
        self.storage = storage_class()
        max_width = kwargs.pop('max_width', 0)
        max_height = kwargs.pop('max_height', 0)
        crop = kwargs.pop('crop', 0)
        self.widget = AjaxImageWidget(
            upload_to=self.upload_to,
            storage_path=storage if storage is not None else '',
            max_width=max_width,
            max_height=max_height,
            crop=crop,
        )
        super(AjaxImageField, self).__init__(*args, **kwargs)

    # noinspection PyMethodOverriding
    def contribute_to_class(self, cls, name, virtual_only=False):
        super(AjaxImageField, self).contribute_to_class(cls, name, virtual_only)
        setattr(cls, self.name, self.descriptor_class(self))

    def get_prep_value(self, value):
        if value is None:
            return None
        return str(value)

    def get_internal_type(self):
        return 'TextField'

    def formfield(self, **kwargs):
        defaults = {'widget': self.widget}
        defaults.update(kwargs)
        return super(AjaxImageField, self).formfield(**defaults)

    def generate_filename(self, instance, filename):
        if callable(self.upload_to):
            filename = self.upload_to(instance, filename)
        else:
            dirname = force_str(datetime.datetime.now().strftime(force_str(self.upload_to)))
            filename = posixpath.join(dirname, filename)
        return self.storage.generate_filename(filename)
