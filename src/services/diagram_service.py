"""
Diagram Service for rendering Mermaid and PlantUML diagrams
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional
import logging
import requests
import base64

logger = logging.getLogger(__name__)


class DiagramService:
    """Service for rendering diagrams from Mermaid and PlantUML syntax"""
    
    def __init__(self):
        self.mermaid_cli_available = self._check_mermaid_cli()
        self.plantuml_available = self._check_plantuml()
        
    def _check_mermaid_cli(self) -> bool:
        """Check if Mermaid CLI (mmdc) is available"""
        try:
            result = subprocess.run(
                ["mmdc", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            logger.info("Mermaid CLI is available")
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            logger.warning("Mermaid CLI not found. Install with: npm install -g @mermaid-js/mermaid-cli")
            return False
    
    def _check_plantuml(self) -> bool:
        """Check if PlantUML is available"""
        try:
            result = subprocess.run(
                ["plantuml", "-version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            logger.info("PlantUML is available")
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError):
            logger.warning("PlantUML not found. Install PlantUML to render diagrams locally")
            return False
    
    def render_mermaid_to_png(
        self,
        mermaid_syntax: str,
        output_path: str,
        width: int = 1200,
        background_color: str = "white"
    ) -> bool:
        """
        Render Mermaid diagram to PNG using Mermaid CLI
        
        Args:
            mermaid_syntax: Mermaid diagram syntax
            output_path: Output PNG file path
            width: Image width in pixels
            background_color: Background color
            
        Returns:
            True if successful, False otherwise
        """
        if not self.mermaid_cli_available:
            logger.error("Mermaid CLI not available")
            return False
        
        try:
            # Create temporary file for mermaid input
            with tempfile.NamedTemporaryFile(mode='w', suffix='.mmd', delete=False) as f:
                f.write(mermaid_syntax)
                temp_input = f.name
            
            # Run mermaid CLI
            cmd = [
                "mmdc",
                "-i", temp_input,
                "-o", output_path,
                "-w", str(width),
                "-b", background_color
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Clean up temp file
            os.unlink(temp_input)
            
            if result.returncode == 0:
                logger.info(f"Successfully rendered Mermaid diagram to {output_path}")
                return True
            else:
                logger.error(f"Mermaid rendering failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error rendering Mermaid diagram: {e}")
            return False
    
    def render_mermaid_to_svg(
        self,
        mermaid_syntax: str,
        output_path: str
    ) -> bool:
        """
        Render Mermaid diagram to SVG using Mermaid CLI
        
        Args:
            mermaid_syntax: Mermaid diagram syntax
            output_path: Output SVG file path
            
        Returns:
            True if successful, False otherwise
        """
        if not self.mermaid_cli_available:
            logger.error("Mermaid CLI not available")
            return False
        
        try:
            # Create temporary file for mermaid input
            with tempfile.NamedTemporaryFile(mode='w', suffix='.mmd', delete=False) as f:
                f.write(mermaid_syntax)
                temp_input = f.name
            
            # Run mermaid CLI for SVG
            cmd = [
                "mmdc",
                "-i", temp_input,
                "-o", output_path
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Clean up temp file
            os.unlink(temp_input)
            
            if result.returncode == 0:
                logger.info(f"Successfully rendered Mermaid diagram to {output_path}")
                return True
            else:
                logger.error(f"Mermaid rendering failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error rendering Mermaid diagram: {e}")
            return False
    
    def render_mermaid_online(
        self,
        mermaid_syntax: str,
        output_path: str
    ) -> bool:
        """
        Render Mermaid diagram using Mermaid.ink online service (fallback)
        
        Args:
            mermaid_syntax: Mermaid diagram syntax
            output_path: Output PNG file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Encode mermaid syntax for URL
            encoded = base64.urlsafe_b64encode(mermaid_syntax.encode('utf-8')).decode('utf-8')
            
            # Use mermaid.ink service
            url = f"https://mermaid.ink/img/{encoded}"
            
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save PNG
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Successfully rendered Mermaid diagram online to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error rendering Mermaid diagram online: {e}")
            return False
    
    def render_plantuml_to_png(
        self,
        plantuml_syntax: str,
        output_path: str
    ) -> bool:
        """
        Render PlantUML diagram to PNG
        
        Args:
            plantuml_syntax: PlantUML diagram syntax
            output_path: Output PNG file path
            
        Returns:
            True if successful, False otherwise
        """
        if not self.plantuml_available:
            logger.error("PlantUML not available, falling back to online service")
            return self.render_plantuml_online(plantuml_syntax, output_path)
        
        try:
            # Create temporary file for PlantUML input
            with tempfile.NamedTemporaryFile(mode='w', suffix='.puml', delete=False) as f:
                f.write(plantuml_syntax)
                temp_input = f.name
            
            # Run PlantUML
            cmd = [
                "plantuml",
                "-tpng",
                temp_input,
                "-o", os.path.dirname(output_path)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # PlantUML creates output with .png extension
            generated_file = temp_input.replace('.puml', '.png')
            if os.path.exists(generated_file):
                os.rename(generated_file, output_path)
                logger.info(f"Successfully rendered PlantUML diagram to {output_path}")
                success = True
            else:
                logger.error("PlantUML did not generate output file")
                success = False
            
            # Clean up temp file
            os.unlink(temp_input)
            
            return success
                
        except Exception as e:
            logger.error(f"Error rendering PlantUML diagram: {e}")
            return False
    
    def render_plantuml_online(
        self,
        plantuml_syntax: str,
        output_path: str
    ) -> bool:
        """
        Render PlantUML diagram using PlantUML online service (fallback)
        
        Args:
            plantuml_syntax: PlantUML diagram syntax
            output_path: Output PNG file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import zlib
            
            # Encode PlantUML syntax (PlantUML encoding algorithm)
            compressed = zlib.compress(plantuml_syntax.encode('utf-8'))
            encoded = base64.b64encode(compressed).decode('utf-8')
            
            # Use PlantUML server
            url = f"http://www.plantuml.com/plantuml/png/{encoded}"
            
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save PNG
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Successfully rendered PlantUML diagram online to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error rendering PlantUML diagram online: {e}")
            return False
    
    def render_diagram(
        self,
        syntax: str,
        diagram_type: str,
        output_path: str,
        use_online: bool = False
    ) -> bool:
        """
        Render diagram of any supported type
        
        Args:
            syntax: Diagram syntax
            diagram_type: Type ('mermaid' or 'plantuml')
            output_path: Output file path
            use_online: Force use of online rendering services
            
        Returns:
            True if successful, False otherwise
        """
        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        if diagram_type.lower() == 'mermaid':
            if use_online or not self.mermaid_cli_available:
                return self.render_mermaid_online(syntax, output_path)
            else:
                # Try PNG first, fallback to online if fails
                success = self.render_mermaid_to_png(syntax, output_path)
                if not success:
                    logger.info("Falling back to online Mermaid rendering")
                    return self.render_mermaid_online(syntax, output_path)
                return success
                
        elif diagram_type.lower() == 'plantuml':
            if use_online or not self.plantuml_available:
                return self.render_plantuml_online(syntax, output_path)
            else:
                return self.render_plantuml_to_png(syntax, output_path)
        else:
            logger.error(f"Unsupported diagram type: {diagram_type}")
            return False
    
    def get_mermaid_html_embed(self, mermaid_syntax: str) -> str:
        """
        Get HTML code to embed Mermaid diagram in Confluence
        
        Args:
            mermaid_syntax: Mermaid diagram syntax
            
        Returns:
            HTML code with Mermaid diagram
        """
        return f"""
<div class="mermaid">
{mermaid_syntax}
</div>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<script>
    mermaid.initialize({{startOnLoad:true}});
</script>
"""
    
    def batch_render_diagrams(
        self,
        diagrams: dict,
        output_dir: str,
        diagram_type: str = 'mermaid',
        use_online: bool = False
    ) -> dict:
        """
        Render multiple diagrams at once
        
        Args:
            diagrams: Dictionary of {name: syntax}
            output_dir: Output directory
            diagram_type: Type of diagrams ('mermaid' or 'plantuml')
            use_online: Use online rendering services
            
        Returns:
            Dictionary of {name: output_path} for successful renders
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        results = {}
        for name, syntax in diagrams.items():
            output_path = str(output_dir / f"{name}.png")
            success = self.render_diagram(syntax, diagram_type, output_path, use_online)
            if success:
                results[name] = output_path
            else:
                logger.error(f"Failed to render diagram: {name}")
        
        logger.info(f"Successfully rendered {len(results)}/{len(diagrams)} diagrams")
        return results
