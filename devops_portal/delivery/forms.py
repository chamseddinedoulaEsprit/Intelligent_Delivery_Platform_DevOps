from django import forms
from .registry import ARTIFACT_TYPES


class NewPipelineForm(forms.Form):
    repository = forms.UUIDField(widget=forms.HiddenInput)
    commit = forms.UUIDField(label='Commit importé (identifiant)')
    request_key = forms.UUIDField(widget=forms.HiddenInput)


class EvidenceForm(forms.Form):
    kind = forms.ChoiceField(label='Type de preuve', choices=[(k, k) for k in ARTIFACT_TYPES])
    payload = forms.JSONField(label='Contenu JSON du rapport', widget=forms.Textarea(attrs={'rows': 9}))
    observed_at = forms.DateTimeField(label='Date réelle de l’observation (avec fuseau)')
    synthetic = forms.BooleanField(label='Données synthétiques de test', required=False)


class ProposalForm(forms.Form):
    title = forms.CharField(label='Intervention proposée', max_length=160)
    artifact_id = forms.UUIDField(label='Identifiant de la preuve ACTION_PROPOSAL')
