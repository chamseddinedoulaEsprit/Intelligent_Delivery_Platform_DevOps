"""Explicit field allowlists: ownership, roots and Git commands are not fields."""
from django import forms
from django.core.exceptions import ValidationError
from workflow.models import Repository
from .services.portal import _local_path


class ProjectForm(forms.Form):
    name = forms.CharField(label='Nom du projet', max_length=160)
    slug = forms.SlugField(label='Identifiant lisible', max_length=160,
        help_text='Lettres ASCII, chiffres, tirets et soulignements ; unique parmi vos projets.')
    description = forms.CharField(label='Description', max_length=2000, required=False,
                                  widget=forms.Textarea(attrs={'rows': 4}))


class RepositoryForm(forms.Form):
    name = forms.CharField(label='Nom du dépôt', max_length=160)
    path = forms.CharField(label='Chemin absolu du dépôt sur le serveur', max_length=4096,
        help_text='Dépôt local existant dans une racine autorisée. Aucun clone ni URL distante.')
    kind = forms.ChoiceField(label='Origine déclarée', choices=Repository.Kind.choices,
        help_text='REAL et SIMULATION utilisent uniquement la lecture Git, sans exécution du dépôt.')
    default_branch = forms.RegexField(label='Branche locale', max_length=255, initial='main',
        regex=r'\A[A-Za-z0-9][A-Za-z0-9._/-]{0,254}\Z')

    def clean_path(self):
        try:
            return _local_path(self.cleaned_data['path'])
        except ValueError:
            raise ValidationError('Utilisez un chemin local absolu valide, sans URL ni traversée.') from None

    def clean_default_branch(self):
        branch = self.cleaned_data['default_branch']
        if any(part in branch for part in ('..', '//', '@{')):
            raise ValidationError('Nom de branche non pris en charge.')
        return branch


class CommitImportForm(forms.Form):
    limit = forms.IntegerField(label='Nombre maximal de commits récents', min_value=1,
        max_value=100, initial=25, help_text='1 à 100 ; réimporter les mêmes SHA ne crée aucun doublon.')


class RepositoryValidationForm(forms.Form):
    pass
