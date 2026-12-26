    // Isolated input replay. The packaged game resolves every contact.
    if(FParse::Param(FCommandLine::Get(),TEXT("BowCamera"))){
        const int32 F=++DuelFrame;
        int32 Take=0;
        FParse::Value(FCommandLine::Get(),TEXT("BowTier="),Take);
        auto Press=[&](FKey Button,bool Down){
            PC->InputKey(FInputKeyEventArgs(nullptr,INPUTDEVICEID_NONE,Button,Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,0));
        };
        auto ClickKey=[&](FKey Button){Press(Button,true);Press(Button,false);};
        static int32 ImpactAt=0;
        if(F==8)ClickKey(EKeys::Enter);
        if(F==31){
            // Free one slot in the isolated arena arsenal for the actual workshop product.
            for(int32 I=0;I<SurvivalInventory::Slots;++I){
                if(Inventory->GetSlot(I).Type==SurvivalInventory::Item::WoodenClub){Inventory->RemoveItem(I,1);break;}
            }
            auto& Bag=LocalGoods;
            const int32 Region=DzHabitat::Order[Take];
            for(int& Qty:Bag.stock[Region])Qty=8;
            auto Result=DzExpedition::make(Bag,Region,DzExpedition::ShieldRecipe,[this](SurvivalInventory::Item Product){
                return Inventory->AddItem(static_cast<ESurvivalItem>(Product),1)==1;
            });
            if(Result!=DzExpedition::Result::Done){FPlatformMisc::RequestExit(false);return;}
            for(int32 I=0;I<SurvivalInventory::Slots;++I)
                if(Inventory->GetSlot(I).Type==SurvivalInventory::ShieldAt(Take))Inventory->EquipTo(I,7);
        }
        if(F==35)ClickKey(EKeys::Seven);
        if(F==36 || F==37)ClickKey(EKeys::Y);
        if(F==41){
            TourEye=GetWorld()->SpawnActor<ACameraActor>();
            if(TourEye.IsValid()){
                TourEye->GetCameraComponent()->SetFieldOfView(54.f);
                PC->SetViewTarget(TourEye.Get());
            }
        }
        if(F==46){Atlas=true;Workshop=true;RecipeRank=Take;RecipeChoice=DzExpedition::ShieldRecipe;}
        if(F==68){Atlas=false;Workshop=false;}
        if(F==135)ClickKey(EKeys::L);
        if(F==143 && DuelTarget.IsValid()){
            const auto EnemyPos=DuelTarget->GetActorLocation();
            GetCharacterMovement()->StopMovementImmediately();
            SetActorLocation(FVector(EnemyPos.X-315.,EnemyPos.Y,GetActorLocation().Z+8.),false,nullptr,ETeleportType::TeleportPhysics);
        }
        if(F>=144 && DuelTarget.IsValid()){
            auto* Foe=DuelTarget.Get();
            const auto Delta=Foe->GetActorLocation()-GetActorLocation();
            const auto Ahead=Delta.GetSafeNormal2D();
            PC->SetControlRotation(Ahead.Rotation());
            if(F==155)Press(EKeys::RightMouseButton,true);
            if(!ImpactAt && ShieldGuard.recoil>0){
                ImpactAt=F;
                UE_LOG(LogTemp,Display,TEXT("FilmImpact t=%d f=%d gear=%d hp=%.0f energy=%.2f cost=%.2f"),
                    Take,F,int(ShieldGuard.gear),Vitals->Vitals.Health,Vitals->Vitals.Stamina,ShieldGuard.cost(Foe->Brain.profile()));
            }
            if(ImpactAt){
                const int32 Since=F-ImpactAt;
                if(Since==16)Press(EKeys::RightMouseButton,false);
                if(Since>22 && Delta.Size2D()>137.)AddMovementInput(Ahead,.68f);
                if(Since==31 || Since==71)ClickKey(EKeys::LeftMouseButton);
            }
        }
        if(TourEye.IsValid()){
            FVector Focus=GetActorLocation()+FVector(72,0,30);
            FVector Eye=Focus+FVector(-60.+F*.4,-525.,54.);
            if(F<143 && FigureBuckler){
                Focus=FigureBuckler->GetComponentLocation();
                Eye=Focus+FRotator(5.,-66.+.51*(F-70),0.).Vector()*174.;
            }
            TourEye->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
        }
        if(F>=51 && F<291 && F%3==0){
            const auto Path=FPaths::ProjectSavedDir()/FString::Printf(TEXT("Archery-%d-%04d.png"),Take,F);
            FScreenshotRequest::RequestScreenshot(Path,false,false);
        }
        if(F==305)FPlatformMisc::RequestExit(false);
        return;
    }
